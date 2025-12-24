"""
Database module for Telegram Ads Parser.
Handles SQLite storage with deduplication and upsert logic.
"""

import sqlite3
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, Dict, Any, List


class Database:
    """SQLite database manager with upsert and deduplication."""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or "apartments.db"

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self):
        """
        Initialize database schema with deduplication constraints.

        Unique indexes enforce:
        - No duplicate phone numbers
        - No duplicate telegram usernames
        - No duplicate telegram links
        - No duplicate channel_id + message_id combinations
        """
        with self.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS apartments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL,
                    posted_date TEXT NOT NULL,
                    district TEXT,
                    price_value REAL,
                    price_currency TEXT DEFAULT '$',
                    phone TEXT,
                    telegram_username TEXT,
                    telegram_link TEXT,
                    address TEXT,
                    rental_period TEXT,
                    room_count INTEGER,
                    status TEXT NOT NULL DEFAULT 'virgin',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    seen_count INTEGER DEFAULT 1,
                    last_seen_date TEXT NOT NULL,
                    notes TEXT,

                    CHECK(status IN ('virgin', 'chatted_waiting', 'called_waiting', 'archived_not_available'))
                )
            """)

            # Create unique indexes for deduplication
            # Use partial indexes with WHERE clause to allow NULL values

            # Unique channel + message combination (only for non-manual entries)
            # Manual entries (channel_id=0, message_id=0) are excluded from this constraint
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_message
                ON apartments(channel_id, message_id)
                WHERE channel_id != 0 AND message_id != 0
            """)

            # Unique phone (when not NULL)
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_phone
                ON apartments(phone)
                WHERE phone IS NOT NULL
            """)

            # Unique telegram username (when not NULL)
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_username
                ON apartments(telegram_username)
                WHERE telegram_username IS NOT NULL
            """)

            # Unique telegram link (when not NULL)
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_link
                ON apartments(telegram_link)
                WHERE telegram_link IS NOT NULL
            """)

            # Indexes for common queries
            conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON apartments(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_district ON apartments(district)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_posted_date ON apartments(posted_date)")

            print(f"✓ Database initialized at {self.db_path}")

    def upsert_apartment(self, data: Dict[str, Any]) -> tuple[int, bool]:
        """
        Insert or update apartment record with deduplication.

        Deduplication logic:
        - Check for existing record by phone, telegram_username, telegram_link, or channel_id+message_id
        - If found, update the record and increment seen_count
        - If not found, insert new record

        Args:
            data: Dictionary with keys:
                - channel_id (required)
                - message_id (required)
                - posted_date (required, ISO format)
                - district (optional)
                - price_value (optional)
                - price_currency (optional, default '$')
                - phone (optional)
                - telegram_username (optional)
                - telegram_link (optional)
                - address (optional)
                - rental_period (optional)
                - room_count (optional)

        Returns:
            Tuple of (record_id, is_new) where is_new is True if inserted, False if updated
        """
        with self.get_connection() as conn:
            # Try to find existing record by any unique field
            existing_id = self._find_duplicate(conn, data)

            now = datetime.now().isoformat()

            if existing_id:
                # Update existing record
                conn.execute("""
                    UPDATE apartments SET
                        channel_id = ?,
                        message_id = ?,
                        posted_date = ?,
                        district = ?,
                        price_value = ?,
                        price_currency = ?,
                        phone = ?,
                        telegram_username = ?,
                        telegram_link = ?,
                        address = ?,
                        rental_period = ?,
                        room_count = ?,
                        notes = ?,
                        updated_at = ?,
                        seen_count = seen_count + 1,
                        last_seen_date = ?
                    WHERE id = ?
                """, (
                    data['channel_id'],
                    data['message_id'],
                    data['posted_date'],
                    data.get('district'),
                    data.get('price_value'),
                    data.get('price_currency', '$'),
                    data.get('phone'),
                    data.get('telegram_username'),
                    data.get('telegram_link'),
                    data.get('address'),
                    data.get('rental_period'),
                    data.get('room_count'),
                    data.get('notes'),
                    now,
                    now,
                    existing_id
                ))
                return existing_id, False
            else:
                # Insert new record
                cursor = conn.execute("""
                    INSERT INTO apartments (
                        channel_id, message_id, posted_date, district,
                        price_value, price_currency, phone, telegram_username,
                        telegram_link, address, rental_period, room_count, notes, status,
                        created_at, updated_at, seen_count, last_seen_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    data['channel_id'],
                    data['message_id'],
                    data['posted_date'],
                    data.get('district'),
                    data.get('price_value'),
                    data.get('price_currency', '$'),
                    data.get('phone'),
                    data.get('telegram_username'),
                    data.get('telegram_link'),
                    data.get('address'),
                    data.get('rental_period'),
                    data.get('room_count'),
                    data.get('notes'),
                    'virgin',
                    now,
                    now,
                    1,
                    now
                ))
                return cursor.lastrowid, True

    def _find_duplicate(self, conn: sqlite3.Connection, data: Dict[str, Any]) -> Optional[int]:
        """
        Find duplicate record by checking unique fields.

        Priority order:
        1. channel_id + message_id (only for non-manual entries)
        2. phone
        3. telegram_username
        4. telegram_link

        Returns the ID of the first match found, or None.
        """
        # Check by channel + message ID first (but skip for manual entries where both are 0)
        # Manual entries should not be deduplicated by channel/message ID
        if not (data['channel_id'] == 0 and data['message_id'] == 0):
            cursor = conn.execute("""
                SELECT id FROM apartments
                WHERE channel_id = ? AND message_id = ?
            """, (data['channel_id'], data['message_id']))
            row = cursor.fetchone()
            if row:
                return row[0]

        # Check by phone
        if data.get('phone'):
            cursor = conn.execute("""
                SELECT id FROM apartments WHERE phone = ?
            """, (data['phone'],))
            row = cursor.fetchone()
            if row:
                return row[0]

        # Check by telegram username
        if data.get('telegram_username'):
            cursor = conn.execute("""
                SELECT id FROM apartments WHERE telegram_username = ?
            """, (data['telegram_username'],))
            row = cursor.fetchone()
            if row:
                return row[0]

        # Check by telegram link
        if data.get('telegram_link'):
            cursor = conn.execute("""
                SELECT id FROM apartments WHERE telegram_link = ?
            """, (data['telegram_link'],))
            row = cursor.fetchone()
            if row:
                return row[0]

        return None

    def get_by_id(self, apartment_id: int) -> Optional[Dict[str, Any]]:
        """Get apartment record by ID."""
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM apartments WHERE id = ?", (apartment_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def list_apartments(self, filters: Optional[Dict[str, Any]] = None,
                       limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """
        List apartments with optional filters.

        Filters:
            - status: Filter by status
            - district: Filter by district (case-insensitive partial match)
            - min_price: Minimum price
            - max_price: Maximum price
            - phone: Search by phone
            - telegram_username: Search by username
            - from_date: Filter by posted_date >= from_date (YYYY-MM-DD format)
            - to_date: Filter by posted_date <= to_date (YYYY-MM-DD format)
        """
        query = "SELECT * FROM apartments WHERE 1=1"
        params = []

        if filters:
            if filters.get('status'):
                query += " AND status = ?"
                params.append(filters['status'])

            if filters.get('district'):
                query += " AND LOWER(district) LIKE LOWER(?)"
                params.append(f"%{filters['district']}%")

            if filters.get('min_price'):
                query += " AND price_value >= ?"
                params.append(filters['min_price'])

            if filters.get('max_price'):
                query += " AND price_value <= ?"
                params.append(filters['max_price'])

            if filters.get('phone'):
                query += " AND phone LIKE ?"
                params.append(f"%{filters['phone']}%")

            if filters.get('telegram_username'):
                query += " AND telegram_username LIKE ?"
                params.append(f"%{filters['telegram_username']}%")

            if filters.get('from_date'):
                query += " AND DATE(posted_date) >= DATE(?)"
                params.append(filters['from_date'])

            if filters.get('to_date'):
                query += " AND DATE(posted_date) <= DATE(?)"
                params.append(filters['to_date'])

        query += " ORDER BY posted_date DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def update_status(self, apartment_id: int, new_status: str) -> bool:
        """Update apartment status."""
        valid_statuses = ['virgin', 'chatted_waiting', 'called_waiting', 'archived_not_available']

        if new_status not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")

        with self.get_connection() as conn:
            cursor = conn.execute("""
                UPDATE apartments
                SET status = ?, updated_at = ?
                WHERE id = ?
            """, (new_status, datetime.now().isoformat(), apartment_id))

            return cursor.rowcount > 0

    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        with self.get_connection() as conn:
            # Count by status
            cursor = conn.execute("""
                SELECT status, COUNT(*) as count
                FROM apartments
                GROUP BY status
            """)
            by_status = {row['status']: row['count'] for row in cursor.fetchall()}

            # Count by district
            cursor = conn.execute("""
                SELECT district, COUNT(*) as count
                FROM apartments
                WHERE district IS NOT NULL
                GROUP BY district
                ORDER BY count DESC
                LIMIT 10
            """)
            by_district = {row['district']: row['count'] for row in cursor.fetchall()}

            # Total count
            cursor = conn.execute("SELECT COUNT(*) as total FROM apartments")
            total = cursor.fetchone()['total']

            return {
                'total': total,
                'by_status': by_status,
                'by_district': by_district
            }
