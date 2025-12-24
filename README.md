# Apartment Tracker

Simple web app to manually track apartment rentals.

## Quick Start

```bash
# Start the web app
python3 web_app.py
```

Then open: **http://localhost:5000**

## Features

- ✅ Add apartments manually
- ✅ Track status (virgin → chatted → called → archived)
- ✅ Filter by status and district
- ✅ Simple and clean interface

## Districts

Only these 6 districts available:
- Mirobod
- MirzoUlugbek
- Yunusabad
- Yakkasaray
- Shaykhontohur
- Yashnobod

## Data

All data saved in: `apartments.db`

**Backup regularly:**
```bash
cp apartments.db apartments_backup.db
```

## Files

- `web_app.py` - Main application
- `db.py` - Database operations
- `apartments.db` - Your data
- `templates/index.html` - Web interface
- `requirements.txt` - Dependencies

## Installation

```bash
pip install -r requirements.txt
```

## That's it!

Simple apartment tracking. No bot, no automation, just manual entry and tracking.
