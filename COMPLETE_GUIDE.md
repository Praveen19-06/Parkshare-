# ParkShare+ - Complete Setup & Usage Guide

## 📋 Project Overview

**ParkShare+** is a two-sided parking marketplace platform built with Flask, MySQL, and Leaflet.js. It allows users to either:
- **Book** convenient parking spaces near their location
- **Rent out** their own parking spaces and earn money

## 🏗️ Architecture

### Technology Stack
- **Backend**: Python Flask
- **Database**: MySQL
- **Frontend**: HTML5, CSS3, JavaScript
- **Maps**: Leaflet.js + OpenStreetMap (no API key required)
- **Session Management**: Flask sessions

### Database Structure
```
users
├── user_id (PK)
├── name
├── email (UNIQUE)
└── phone

parking_slot
├── slot_id (PK)
├── user_id (FK → users)
├── location
├── price_per_hour
├── latitude / longitude
├── available (BOOLEAN)
├── available_from / available_to (datetime)
└── created_at

booking
├── booking_id (PK)
├── slot_id (FK → parking_slot)
├── user_id (FK → users)
├── start_time / end_time
├── total_price
├── status (pending, confirmed, completed, cancelled)
└── created_at

payment
├── payment_id (PK)
├── booking_id (FK → booking)
├── user_id (FK → users)
├── amount
├── status (pending, paid, failed, refunded)
├── payment_method
└── created_at
```

## 🚀 Installation & Setup

### Prerequisites
- Python 3.7+
- MySQL Server (local or remote)
- pip package manager
- Modern web browser

### Step 1: Set Up MySQL Database

```bash
# Connect to MySQL
mysql -u root -p

# Run the database setup script
mysql -u root -p < database/parkshare.sql
```

**Default Sample Credentials:**
- Email: `john@example.com`
- Email: `jane@example.com`
- Email: `raj@example.com`

### Step 2: Update Database Connection (if needed)

Edit `config.py`:
```python
import mysql.connector

db = mysql.connector.connect(
    host="localhost",      # Your MySQL host
    user="root",          # Your MySQL username
    password="your_password",  # Your MySQL password
    database="parkshare"
)

cursor = db.cursor()
```

### Step 3: Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Flask Application

```bash
python app.py
```

The app will be available at: `http://127.0.0.1:5000`

## 📱 User Flows

### 1. HOMEPAGE
- Clean, modern landing page
- Two main CTA buttons: "Book a Parking Slot" & "Rent a Parking Slot"
- Features section highlighting benefits
- How it works section with 4 steps

**Route**: `/`

### 2. LOGIN PAGE
- Email & Name-based authentication
- Creates new user if doesn't exist
- Stores session for authenticated requests
- Redirects to dashboard after successful login

**Route**: `/login`

### 3. BOOK PARKING FLOW

#### Step A: Map Page
- Shows Leaflet map with all available parking slots
- Markers show parking location with price
- Sidebar lists all parking slots
- Click marker or slot to view details

**Route**: `/book-parking`
**API**: `GET /get_slots` - Returns JSON array of available slots

#### Step B: Parking Details
- Shows full details of selected parking
- Owner name & email
- Price per hour
- Location with coordinates
- "Continue to Book" button

**Route**: `/parking/<slot_id>`
**API**: `GET /get_slot/<slot_id>` - Returns slot details with owner info

#### Step C: Booking Time Selection
- Select check-in time (datetime-local)
- Select check-out time (datetime-local)
- Real-time price calculation
- Shows booking summary
- "Proceed to Payment" button

**Route**: `/booking/<slot_id>`
**API**: `POST /booking/<slot_id>` - Stores booking details in session

#### Step D: Payment Page
- Shows booking summary
- Displays QR code for UPI payment
- "Complete Payment" button
- Saves booking & payment to database on confirmation

**Route**: `/payment`
**API**: `POST /complete-payment` - Creates booking & payment records

### 4. RENT PARKING FLOW

#### Step A: Rent Parking Form
- Enter parking location
- Set price per hour (₹)
- Select available time range
- Interactive map to pinpoint location
- Click on map to set latitude/longitude

**Route**: `/rent-parking`
**API**: `POST /rent-parking` - Creates new parking_slot record

### 5. USER DASHBOARD

After login, users see their dashboard with two sections:

#### My Booked Parking
- List all bookings with details
- Shows start/end times
- Price & status
- Link to book more slots

#### My Rented Parking
- List all parking spaces they're renting out
- Availability status
- Price per hour
- Available time range
- Link to add more spaces

**Route**: `/dashboard`
**API**: `GET /dashboard` - Fetches bookings & rented slots

## 🔐 Security Features

- Session-based authentication
- User validation on protected routes
- Database constraints & foreign keys
- Input validation on forms
- CSRF protection ready (can be added)

## 🗺️ Map Integration

### Technologies
- **Leaflet.js**: Open-source map library
- **OpenStreetMap**: Free tile layer (no API key)
- **Features**:
  - Click markers to view details
  - Click map to select location (rent page)
  - Real-time zoom & pan
  - Automatic marker clustering (can be added)

## 📱 Responsive Design

- Mobile-first approach
- Works on desktop, tablet, mobile
- Touch-friendly buttons & forms
- Adaptive sidebar for maps
- Responsive grid layouts

## 🎨 UI/UX Features

- Modern gradient header
- Card-based design
- Color-coded status badges
- Smooth animations & transitions
- Form validation with error messages
- Success/error notifications
- Empty states with CTAs

## 📊 Sample Data

### 10 Pre-seeded Parking Locations (Chennai)
1. T Nagar Parking - ₹50/hr
2. Marina Beach Parking - ₹40/hr
3. Egmore Station Parking - ₹35/hr
4. Mylapore Temple Parking - ₹45/hr
5. Velachery Parking - ₹30/hr
6. Guindy Park Parking - ₹25/hr
7. Besant Nagar Parking - ₹55/hr
8. Adyar Parking - ₹35/hr
9. Thiruvanmiyur Parking - ₹40/hr
10. Tambaram Station Parking - ₹20/hr

### Sample Users
- John Doe (john@example.com)
- Jane Smith (jane@example.com)
- Raj Kumar (raj@example.com)

## 📂 File Structure

```
parkshare+/
├── app.py                    # Flask main application with all routes
├── config.py                 # MySQL database connection
├── requirements.txt          # Python dependencies
├── database/
│   └── parkshare.sql        # Database schema & sample data
├── templates/                # HTML templates
│   ├── index.html           # Homepage
│   ├── login.html           # Login page
│   ├── book_parking.html    # Map page for booking
│   ├── parking_details.html # Parking slot details
│   ├── booking.html         # Select booking time
│   ├── payment.html         # Payment page with QR
│   ├── rent_parking.html    # Rent parking form
│   ├── dashboard.html       # User dashboard
│   └── map.html             # (Legacy - kept for compatibility)
├── static/
│   ├── css/
│   │   └── style.css        # Comprehensive styling
│   └── js/
│       ├── script.js        # Utility functions
│       ├── booking.js       # Booking map functionality
│       ├── rent.js          # Rent page map functionality
│       └── map.js           # (Legacy - same as booking.js)
└── SETUP_GUIDE.md           # This file
```

## 🔗 API Endpoints

### Authentication
- `GET /login` - Login page
- `POST /login` - Authenticate user
- `GET /logout` - Logout user

### Parking Slot Management
- `GET /get_slots` - Get all available parking slots (JSON)
- `GET /get_slot/<slot_id>` - Get specific slot details (JSON)

### Booking
- `POST /rent-parking` - Add new parking space
- `GET /rent-parking` - Rent parking form page
- `POST /booking/<slot_id>` - Create booking
- `GET /booking/<slot_id>` - Booking time selection

### Payment & Dashboard
- `GET /payment` - Payment page
- `POST /complete-payment` - Process payment
- `GET /dashboard` - User dashboard

## 🛠️ Customization

### Change Default City/Location

Edit `static/js/booking.js` and `static/js/rent.js`:
```javascript
// Change these coordinates to your city
var map = L.map('map').setView([13.0827, 80.2707], 12);
// [latitude, longitude, zoom_level]
```

### Modify Price Range

Edit `static/js/rent.js`:
```html
<input type="number" min="10" max="500" step="5">
<!-- Adjust min, max, and step values -->
```

### Change Color Scheme

Edit `static/css/style.css`:
```css
:root {
    --primary-color: #3498db;      /* Change to your color */
    --secondary-color: #2c3e50;
    --success-color: #27ae60;
    /* etc. */
}
```

## 🐛 Troubleshooting

### Issue: "connection refused"
**Solution**: Ensure MySQL is running and credentials in `config.py` are correct

### Issue: "No module named 'flask'"
**Solution**: Run `pip install -r requirements.txt`

### Issue: "Table 'parkshare.users' doesn't exist"
**Solution**: Run `mysql -u root -p < database/parkshare.sql`

### Issue: Map not loading
**Solution**: Check browser console for errors. Ensure Leaflet CDN is accessible

### Issue: Bookings not saving
**Solution**: Check MySQL error logs and verify database schema was created

### Issue: Images not loading
**Solution**: Place image files in `static/images/` directory

## 📈 Future Enhancements

- [ ] Payment gateway integration (Razorpay, PayPal)
- [ ] Email notifications
- [ ] SMS alerts
- [ ] Ratings & reviews
- [ ] Advanced search filters
- [ ] Booking history
- [ ] Refund management
- [ ] Admin panel
- [ ] Analytics dashboard
- [ ] Mobile app (React Native)
- [ ] Real-time notifications (WebSocket)
- [ ] Map clustering
- [ ] Saved favorites

## 📝 Development Notes

### Adding New Features

1. **Create Flask route** in `app.py`
2. **Create HTML template** in `templates/`
3. **Add CSS** if needed in `static/css/style.css`
4. **Add JavaScript** if needed in `static/js/`
5. **Test thoroughly** across devices

### Database Queries

Common patterns for queries:
```python
# SELECT
cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
result = cursor.fetchone()  # or fetchall()

# INSERT
cursor.execute("INSERT INTO users (name, email) VALUES (%s, %s)", (name, email))
db.commit()

# UPDATE
cursor.execute("UPDATE parking_slot SET available = FALSE WHERE slot_id = %s", (slot_id,))
db.commit()
```

## 🔒 Production Deployment

Before deploying to production:

1. **Change secret key** in Flask app
2. **Hash passwords** using bcrypt
3. **Set debug=False** in `app.run()`
4. **Use HTTPS** (SSL certificate)
5. **Add rate limiting**
6. **Implement CSRF protection**
7. **Add input sanitization**
8. **Use environment variables** for sensitive data
9. **Set up proper logging**
10. **Implement automated backups**

## 📞 Support & Contact

For issues or questions:
1. Check this guide first
2. Review code comments
3. Check browser console for errors
4. Verify database setup

## 📄 License

This project is open source for educational purposes.

---

**Version**: 1.0.0  
**Last Updated**: March 2026  
**Status**: ✅ Complete and Ready for Use
