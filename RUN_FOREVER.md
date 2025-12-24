# Keep Apartment Tracker Running 24/7

## ✅ Simple Solution (Recommended)

### Option 1: Run in Background (Easiest)

Open Terminal and run:
```bash
cd /Users/muje/Desktop/tracl
nohup python3 web_app.py > app.log 2>&1 &
```

**This will:**
- ✅ Run in background
- ✅ Keep running even if you close Terminal
- ✅ Restart on system reboot (just run command again)
- ✅ Logs saved to `app.log`

**To check if running:**
```bash
curl http://localhost:5000
```

**To stop:**
```bash
pkill -f "python3 web_app.py"
```

---

### Option 2: Keep Terminal Open

Simply run:
```bash
cd /Users/muje/Desktop/tracl
python3 web_app.py
```

Keep the Terminal window open. Press `Ctrl+C` to stop.

---

### Option 3: Login Script (Auto-start)

1. Open **System Settings** → **Users & Groups** → **Login Items**
2. Click **+** button
3. Navigate to `/Users/muje/Desktop/tracl/start_app.command`
4. Add it to login items

Create the script:
```bash
cat > /Users/muje/Desktop/tracl/start_app.command << 'EOF'
#!/bin/bash
cd /Users/muje/Desktop/tracl
python3 web_app.py
EOF

chmod +x /Users/muje/Desktop/tracl/start_app.command
```

Now it will start automatically when you login!

---

## 🎯 Best Practice

**For 24/7 operation:**

1. Run this command ONCE:
```bash
cd /Users/muje/Desktop/tracl && nohup python3 web_app.py > app.log 2>&1 &
```

2. Add to your shell profile so it runs on every Terminal start:
```bash
echo 'cd /Users/muje/Desktop/tracl && nohup python3 web_app.py > app.log 2>&1 &' >> ~/.zshrc
```

---

## 📝 Useful Commands

**Check if running:**
```bash
ps aux | grep web_app.py | grep -v grep
```

**View logs:**
```bash
tail -f /Users/muje/Desktop/tracl/app.log
```

**Restart app:**
```bash
pkill -f "python3 web_app.py"
cd /Users/muje/Desktop/tracl && nohup python3 web_app.py > app.log 2>&1 &
```

---

## ✨ You're All Set!

Just run the command once and your app will stay running until you manually stop it or restart your computer.
