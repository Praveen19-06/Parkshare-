# ParkShare+ - Parking Booking Application

## 📋 Project Overview

ParkShare+ is a web-based parking booking application built with Flask and MySQL. It allows users to view available parking spaces on a map and book them in real-time.

## 🚀 Features

- **Interactive Map**: View parking slots using OpenStreetMap + Leaflet.js
- **Real-time Availability**: See available parking spaces
- **Easy Booking**: One-click parking slot booking
- **Responsive Design**: Works on desktop and mobile devices
- **MySQL Integration**: Persistent data storage
- **RESTful API**: `/get_slots` endpoint for fetching parking data

## 📁 Project Structure

```
parkshare+/
├── app.py                 # Flask main application
├── config.py              # Database configuration
├── requirements.txt       # Python dependencies
├── database/
│   └── parkshare.sql     # Database schema & sample data
├── templates/
│   ├── index.html        # Homepage
│   ├── map.html          # Map page
│   ├── login.html        # Login page (optional)
│   ├── register.html     # Register page (optional)
│   └── booking.html      # Booking page (optional)
└── static/
    ├── css/
    │   └── style.css     # Global styling
    ├── js/
    │   ├── script.js     # Utility functions
    │   └── map.js        # Map functionality
    └── images/           # Image assets
```

## 🔧 Installation & Setup

### Prerequisites

- Python 3.7+
- MySQL Server running locally
- pip (Python package manager)

### Step 1: Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Set Up MySQL Database

1. Open MySQL Command Line or MySQL Workbench
2. Execute the SQL script to create the database and tables:

```bash
mysql -u root -p < database/parkshare.sql
```

**Note**: The script uses default credentials. Update `config.py` if you have different MySQL credentials.

### Step 3: Update Database Credentials (if needed)

Edit `config.py`:

```python
import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    user="your_mysql_user",      # Change this
    password="your_mysql_password", # Change this
    database="parkshare"
)

cursor = db.cursor()
```

### Step 4: Run the Application

```bash
python app.py
```

The application will start at: `http://127.0.0.1:5000`

## 🌐 How to Use

### Homepage
- Visit the homepage to see the ParkShare+ introduction
- Click "Open Parking Map" to view available parking slots

### Map Page
- **View Parking Slots**: All available parking spaces are shown as blue markers
- **Select a Parking**: Click on a marker or select from the sidebar
- **Book a Parking**: Fill in check-in/check-out times and click "Confirm Booking"
- **Booking Confirmation**: Receive total price and booking confirmation

## 📡 API Endpoints

### Get All Parking Slots
```
GET /get_slots
Response: JSON array of parking slots
```

Example Response:
```json
[
    {
        "id": 1,
        "location": "T Nagar Parking",
        "price": 50.00,
        "lat": 13.0827,
        "lng": 80.2707,
        "available": true
    }
]
```

### Book a Parking Slot
```
POST /book
Content-Type: application/json

Request Body:
{
    "slot_id": 1,
    "driver_id": 1,
    "start_time": "2026-03-07 14:00:00",
    "end_time": "2026-03-07 15:00:00"
}

Response:
{
    "success": true,
    "message": "Booking Successful",
    "total_price": 50.00
}
```

### Get Booking Details
```
GET /bookings
Response: JSON array of recent bookings
```

## 🗄️ Database Schema

### parking_slot Table
```
slot_id (INT) - Primary Key
location (VARCHAR) - Parking location name
price_per_hour (DECIMAL) - Hourly rate
latitude (DECIMAL) - GPS latitude
longitude (DECIMAL) - GPS longitude
available (BOOLEAN) - Availability status
created_at (TIMESTAMP) - Creation timestamp
```

### booking Table
```
booking_id (INT) - Primary Key
slot_id (INT) - Foreign Key to parking_slot
driver_id (INT) - Foreign Key to driver
start_time (DATETIME) - Booking start time
end_time (DATETIME) - Booking end time
status (ENUM) - 'active', 'completed', 'cancelled'
total_price (DECIMAL) - Total booking cost
created_at (TIMESTAMP) - Creation timestamp
```

### driver Table
```
driver_id (INT) - Primary Key
email (VARCHAR) - Email address
password (VARCHAR) - Password (hashed recommended)
phone (VARCHAR) - Phone number
name (VARCHAR) - Driver name
created_at (TIMESTAMP) - Creation timestamp
```

## 🎨 Customization

### Add More Parking Slots
Edit `database/parkshare.sql` and add more INSERT statements:
```sql
INSERT INTO parking_slot (location, price_per_hour, latitude, longitude, available) VALUES
('Your Location', 50, 13.0827, 80.2707, TRUE);
```

### Change Map Center
Edit `static/js/map.js`:
```javascript
var map = L.map('map').setView([13.0827, 80.2707], 13);
// Change [13.0827, 80.2707] to your desired coordinates
// Last number (13) is zoom level
```

### Modify Pricing
Update prices in the database or `database/parkshare.sql`:
```sql
UPDATE parking_slot SET price_per_hour = 75 WHERE slot_id = 1;
```

## 🔒 Security Notes

⚠️ **Important**: This is a development version. For production:
- Hash passwords using bcrypt
- Implement user authentication
- Use environment variables for database credentials
- Add CSRF protection
- Implement rate limiting
- Use HTTPS

## 🐛 Troubleshooting

### Error: "Connection refused"
- Ensure MySQL server is running
- Check your credentials in `config.py`
- Verify database name is "parkshare"

### Error: "No module named 'flask'"
- Run: `pip install -r requirements.txt`

### Error: "Table doesn't exist"
- Execute: `mysql -u root -p < database/parkshare.sql`
- Verify you're using the correct database

### Map not loading
- Check browser console for JavaScript errors
- Ensure Leaflet CDN is accessible
- Verify `/get_slots` API endpoint returns data

## 📞 Support

For issues or questions, check the code comments and ensure:
1. MySQL is running
2. All dependencies are installed
3. Database schema is created
4. Flask app is running on port 5000

## 📄 License

This project is open source and available for personal and educational use.

---

**Happy Parking! 🅿️**
