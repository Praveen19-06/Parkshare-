# ParkShare+ - Quick Start Guide

## ⚡ Get Running in 5 Minutes

### 1️⃣ Setup MySQL Database
```bash
mysql -u root -p < database/parkshare.sql
```
*Enter your MySQL password when prompted*

If the database or tables were dropped in MySQL Workbench, restore them with:
```bash
mysql -u root -p < database/restore_parkshare.sql
```

### 2️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 3️⃣ Update Database Credentials (if needed)
Edit `config.py` with your MySQL user/password

### 4️⃣ Run the App
```bash
python app.py
```

### 5️⃣ Open in Browser
Go to: `http://127.0.0.1:5000`

---

## 🎯 Test the App

### Test Booking Flow
1. Click "Book a Parking Slot"
2. Enter email: `john@example.com`, name: `Test User`
3. You're logged in!
4. Click "Find Nearby Parking Slots"
5. See map with 10 parking locations
6. Click on a marker or slot in sidebar
7. Select check-in/check-out times
8. See automated price calculation
9. Proceed to payment (dummy QR code)
10. Booking saved to database ✓

### Test Rental Flow
1. From dashboard, click "Rent Parking"
2. Click on map to select location
3. Fill in form:
   - Location: "My Parking Space"
   - Price: 75
   - Available from: Today
   - Available until: Tomorrow
4. Click "List Parking Space"
5. Your slot appears on map for others to book ✓

### Test User Dashboard
1. After booking, view dashboard
2. See your booked parking slots
3. See your listed parking spaces
4. Edit or manage listings

---

## 📋 Sample Test Credentials

### Pre-loaded Users
```
Email: john@example.com
Email: jane@example.com  
Email: raj@example.com
```

All users have sample parking slots available to book!

---

## 🗺️ Sample Parking Locations

All in Chennai with real coordinates:
- T Nagar - ₹50/hr
- Marina Beach - ₹40/hr
- Egmore Station - ₹35/hr
- And 7 more...

---

## ✅ Verification Checklist

- [ ] MySQL is running
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Database created (`mysql -u root -p < database/parkshare.sql`)
- [ ] `config.py` has correct credentials
- [ ] Flask app runs without errors
- [ ] Can access `http://127.0.0.1:5000`
- [ ] Login works
- [ ] Map displays with markers
- [ ] Can book parking
- [ ] Can list parking
- [ ] Dashboard shows bookings

---

## 🔧 Common Issues & Fixes

| Issue | Solution |
|-------|----------|
| Connection refused | Start MySQL: `mysql.server start` |
| ModuleNotFoundError | Run `pip install -r requirements.txt` |
| Table doesn't exist | Run database setup script |
| Map not loading | Clear browser cache, check Leaflet CDN |
| 404 errors | Ensure Flask app is running |

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `app.py` | All Flask routes & logic |
| `config.py` | MySQL connection |
| `database/parkshare.sql` | Database schema |
| `templates/*.html` | Web pages |
| `static/css/style.css` | All styling |
| `static/js/*.js` | JavaScript functionality |

---

## 🚀 Next Steps

1. ✅ Run the app
2. ✅ Test all flows
3. ✅ Explore the code
4. ✅ Customize for your needs
5. ✅ Deploy to production

---

## 📚 Full Documentation

See `COMPLETE_GUIDE.md` for detailed setup & customization options

---

**Happy Parking! 🅿️**
