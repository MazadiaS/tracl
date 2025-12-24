#!/usr/bin/env python3
"""
Web UI for Telegram Ads Parser
A clean web interface to view and manage apartment leads
"""

from flask import Flask, render_template, jsonify, request
from db import Database
from datetime import datetime
import threading
import asyncio

app = Flask(__name__)
db = Database()


# =============================================================================
# WEB ROUTES
# =============================================================================

@app.route('/')
def index():
    """Main dashboard page."""
    return render_template('index.html')


@app.route('/api/apartments')
def get_apartments():
    """Get all apartments with optional filters."""
    filters = {}

    # Get filter parameters from query string
    if request.args.get('status'):
        filters['status'] = request.args.get('status')

    if request.args.get('district'):
        filters['district'] = request.args.get('district')

    if request.args.get('min_price'):
        filters['min_price'] = float(request.args.get('min_price'))

    if request.args.get('max_price'):
        filters['max_price'] = float(request.args.get('max_price'))

    if request.args.get('phone'):
        filters['phone'] = request.args.get('phone')

    if request.args.get('telegram_username'):
        filters['telegram_username'] = request.args.get('telegram_username')

    if request.args.get('from_date'):
        filters['from_date'] = request.args.get('from_date')

    if request.args.get('to_date'):
        filters['to_date'] = request.args.get('to_date')

    limit = int(request.args.get('limit', 100))
    offset = int(request.args.get('offset', 0))

    apartments = db.list_apartments(filters=filters, limit=limit, offset=offset)

    # Convert to format expected by old template (price_usd instead of price_value)
    for apt in apartments:
        apt['price_usd'] = apt.get('price_value', 0)

    return jsonify({
        'success': True,
        'count': len(apartments),
        'apartments': apartments
    })


@app.route('/api/apartments/<int:apartment_id>')
def get_apartment(apartment_id):
    """Get single apartment details."""
    apartment = db.get_by_id(apartment_id)

    if not apartment:
        return jsonify({'success': False, 'error': 'Not found'}), 404

    # Convert to format expected by old template
    apartment['price_usd'] = apartment.get('price_value', 0)

    return jsonify({'success': True, 'apartment': apartment})


@app.route('/api/apartments/<int:apartment_id>/status', methods=['POST'])
def update_status(apartment_id):
    """Update apartment status."""
    data = request.json
    new_status = data.get('status')

    valid_statuses = ['virgin', 'chatted_waiting', 'called_waiting', 'archived_not_available']

    if new_status not in valid_statuses:
        return jsonify({
            'success': False,
            'error': f'Invalid status. Must be one of: {valid_statuses}'
        }), 400

    success = db.update_status(apartment_id, new_status)

    if success:
        apartment = db.get_by_id(apartment_id)
        return jsonify({'success': True, 'apartment': apartment})
    else:
        return jsonify({'success': False, 'error': 'Failed to update'}), 500


@app.route('/api/apartments', methods=['POST'])
def create_apartment():
    """Create new apartment (for old template compatibility)."""
    data = request.json

    # Convert price_usd to price_value for new database
    apartment_data = {
        'channel_id': 0,  # Manual entry
        'message_id': 0,  # Manual entry
        'posted_date': datetime.now().isoformat(),
        'district': data.get('district'),
        'price_value': data.get('price_usd'),
        'price_currency': '$',
        'phone': data.get('phone'),
        'telegram_username': data.get('telegram_username'),
        'telegram_link': data.get('telegram_link'),
        'address': data.get('address_area'),
        'notes': data.get('notes')
    }

    try:
        record_id, is_new = db.upsert_apartment(apartment_data)

        # Update status if provided
        if data.get('status'):
            db.update_status(record_id, data['status'])

        apartment = db.get_by_id(record_id)
        apartment['price_usd'] = apartment.get('price_value', 0)

        return jsonify({'success': True, 'apartment': apartment})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/apartments/<int:apartment_id>', methods=['PUT'])
def update_apartment(apartment_id):
    """Update apartment (for old template compatibility)."""
    data = request.json

    # Get existing apartment
    existing = db.get_by_id(apartment_id)
    if not existing:
        return jsonify({'success': False, 'error': 'Not found'}), 404

    try:
        # Direct UPDATE without deduplication logic
        with db.get_connection() as conn:
            conn.execute("""
                UPDATE apartments SET
                    district = ?,
                    price_value = ?,
                    phone = ?,
                    telegram_username = ?,
                    telegram_link = ?,
                    address = ?,
                    notes = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                data.get('district', existing['district']),
                data.get('price_usd', existing['price_value']),
                data.get('phone', existing['phone']),
                data.get('telegram_username', existing['telegram_username']),
                data.get('telegram_link', existing['telegram_link']),
                data.get('address_area', existing['address']),
                data.get('notes', existing.get('notes')),
                datetime.now().isoformat(),
                apartment_id
            ))

        # Update status if provided
        if data.get('status'):
            db.update_status(apartment_id, data['status'])

        apartment = db.get_by_id(apartment_id)
        apartment['price_usd'] = apartment.get('price_value', 0)

        return jsonify({'success': True, 'apartment': apartment})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/apartments/<int:apartment_id>', methods=['DELETE'])
def delete_apartment(apartment_id):
    """Delete apartment (for old template compatibility)."""
    try:
        with db.get_connection() as conn:
            cursor = conn.execute("DELETE FROM apartments WHERE id = ?", (apartment_id,))
            if cursor.rowcount == 0:
                return jsonify({'success': False, 'error': 'Not found'}), 404

        return jsonify({'success': True, 'message': 'Deleted'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/districts')
def get_districts():
    """Get list of unique districts."""
    try:
        with db.get_connection() as conn:
            cursor = conn.execute("SELECT DISTINCT district FROM apartments WHERE district IS NOT NULL ORDER BY district")
            districts = [row['district'] for row in cursor.fetchall()]

        return jsonify(districts)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/stats')
def get_stats():
    """Get basic database statistics."""
    with db.get_connection() as conn:
        # Just count by status
        cursor = conn.execute("""
            SELECT status, COUNT(*) as count
            FROM apartments
            GROUP BY status
        """)
        by_status = {row['status']: row['count'] for row in cursor.fetchall()}

        # Total count
        cursor = conn.execute("SELECT COUNT(*) as total FROM apartments")
        total = cursor.fetchone()['total']

    return jsonify({
        'success': True,
        'total': total,
        'by_status': by_status
    })


# Filter endpoints removed - manual mode only


# =============================================================================
# MAIN
# =============================================================================

if __name__ == '__main__':
    # Initialize database
    db.init_schema()

    print("=" * 70)
    print("🏠 Apartment Tracker - Manual Entry Mode")
    print("=" * 70)
    print()
    print("📊 Dashboard: http://localhost:5000")
    print()
    print("💡 Click '+ Add Apartment' to add entries manually")
    print("   All data is saved automatically to apartments.db")
    print()
    print("=" * 70)

    # Run Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)
