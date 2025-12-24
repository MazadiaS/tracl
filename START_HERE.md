# 🏠 Apartment Tracker - Quick Start

## ✅ System is Ready in Manual Mode!

All automatic Telegram features have been removed. This is now a **simple apartment tracking database** that you manage yourself.

---

## 🚀 Get Started (3 Simple Steps)

### **Step 1: Start the Web App**
```bash
cd /Users/muje/Desktop/tracl
python3 web_app.py
```

### **Step 2: Open in Browser**
Go to: **http://localhost:5000**

### **Step 3: Start Adding Apartments**
Click the **"+ Add Apartment"** button and fill in:
- District (e.g., Yashnobod)
- Price (e.g., 500)
- Phone (e.g., 998901234567)
- Other details

---

## 📊 Current Status

✅ **Database:** Empty (0 apartments) - Ready for your data
✅ **Web Interface:** Running at http://localhost:5000
✅ **Mode:** Manual entry only
❌ **Telegram Bot:** Disabled (not needed)

---

## 🎯 What You Can Do

### **Add Apartments**
- Click "+ Add Apartment" button
- Fill in the form
- Save

### **Track Progress**
- **virgin** = Haven't contacted yet
- **chatted_waiting** = Sent message, waiting
- **called_waiting** = Called, waiting
- **archived_not_available** = No longer available

### **Search & Filter**
- Filter by district
- Filter by price range
- Filter by status
- Search by phone or Telegram

### **Manage Entries**
- **Edit** - Update apartment details
- **Status** - Change status
- **Del** - Remove from database

---

## 📱 Example Workflow

**Scenario:** You find apartment ads on Telegram

1. **Add to tracker:**
   - Click "+ Add Apartment"
   - Enter: Yashnobod, $450, 998901234567
   - Save

2. **Call the landlord:**
   - Use the phone number from the table
   - Update status to "called_waiting"

3. **Track result:**
   - If available → Keep as "called_waiting"
   - If not available → Change to "archived"
   - If interested → Change to "chatted_waiting"

4. **Find best options:**
   - Filter: Status = "virgin" (not contacted)
   - Filter: Price < $500
   - Filter: District = "Yashnobod"

---

## 🗂️ Your Data

**Stored in:**
```
apartments.db
```

**Backup:**
```bash
cp apartments.db apartments_backup.db
```

---

## 🎨 Web Interface

### **Main Table:**
Shows all apartments with:
- ID
- District
- Price
- Phone
- Telegram
- Status
- Notes
- Created date
- Actions (Edit/Status/Del)

### **Statistics:**
- Total apartments
- Count by status
- Count by district
- Average price

---

## 🔧 Common Tasks

### **Stop Web App:**
Press `Ctrl+C` in the terminal

### **Restart Web App:**
```bash
python3 web_app.py
```

### **View Database:**
```bash
sqlite3 apartments.db
SELECT * FROM apartments;
```

### **Export to CSV:**
```bash
sqlite3 apartments.db
.mode csv
.output my_apartments.csv
SELECT * FROM apartments;
.quit
```

---

## 📖 More Documentation

- **[MANUAL_MODE.md](MANUAL_MODE.md)** - Detailed manual mode guide
- **[README.md](README.md)** - Full project documentation
- **[IMPROVEMENTS.md](IMPROVEMENTS.md)** - Recent enhancements

---

## 🎉 You're All Set!

**Next steps:**
1. Open **http://localhost:5000**
2. Click **"+ Add Apartment"**
3. Start tracking your apartment search!

---

**Happy apartment hunting! 🏠✨**
