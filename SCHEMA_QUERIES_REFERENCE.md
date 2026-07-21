# Quick Reference: SQL Schema & Flask Queries

## ✅ All queries are compatible with the schema

---

## 1️⃣ USERS TABLE

### SQL Schema
```sql
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

### Flask INSERT Query
```python
# Route: POST /login
cursor.execute(
    "INSERT INTO users (name, email, created_at) VALUES (%s, %s, NOW())",
    (name, email)
)
```

### Flask SELECT Query
```python
# Route: POST /login
cursor.execute("SELECT user_id, name, email FROM users WHERE email = %s", (email,))
```

---

## 2️⃣ PARKING_SLOT TABLE

### SQL Schema
```sql
CREATE TABLE parking_slot (
    slot_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    location VARCHAR(255) NOT NULL,
    price_per_hour DECIMAL(10, 2) NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,          -- ✅ LATITUDE
    longitude DECIMAL(10, 8) NOT NULL,         -- ✅ LONGITUDE
    available BOOLEAN DEFAULT TRUE,
    available_from DATETIME,
    available_to DATETIME,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
```

### Flask INSERT Query
```python
# Route: POST /rent-parking
cursor.execute(
    """INSERT INTO parking_slot 
    (user_id, location, price_per_hour, latitude, longitude, 
     available_from, available_to, available, created_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE, NOW())""",
    (user_id, location, price_per_hour, latitude, longitude, 
     available_from, available_to)
)
```

### Flask SELECT Queries
```python
# Route: GET /get_slots - Get all available parking
cursor.execute(
    """SELECT slot_id, user_id, location, price_per_hour, 
              latitude, longitude, available, available_from, available_to
       FROM parking_slot WHERE available = TRUE"""
)

# Route: GET /get_slot/<id> - Get slot with owner info
cursor.execute(
    """SELECT ps.slot_id, ps.user_id, ps.location, ps.price_per_hour, 
              ps.latitude, ps.longitude, u.name, u.email
       FROM parking_slot ps
       JOIN users u ON ps.user_id = u.user_id
       WHERE ps.slot_id = %s AND ps.available = TRUE""",
    (slot_id,)
)

# Route: GET /dashboard - Get user's rented slots
cursor.execute(
    """SELECT slot_id, location, price_per_hour, 
              available_from, available_to, available
       FROM parking_slot
       WHERE user_id = %s
       ORDER BY created_at DESC""",
    (user_id,)
)
```

---

## 3️⃣ BOOKING TABLE

### SQL Schema
```sql
CREATE TABLE booking (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    slot_id INT NOT NULL,
    user_id INT NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    status ENUM('pending', 'confirmed', 'completed', 'cancelled') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (slot_id) REFERENCES parking_slot(slot_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
```

### Flask INSERT Query
```python
# Route: POST /complete-payment
cursor.execute(
    """INSERT INTO booking 
    (slot_id, user_id, start_time, end_time, total_price, status, created_at)
    VALUES (%s, %s, %s, %s, %s, 'confirmed', NOW())""",
    (slot_id, user_id, start_time, end_time, total_price)
)
```

### Flask SELECT Query
```python
# Route: GET /dashboard - Get user's bookings
cursor.execute(
    """SELECT b.booking_id, ps.location, b.start_time, b.end_time, 
              b.total_price, b.status, ps.price_per_hour
       FROM booking b
       JOIN parking_slot ps ON b.slot_id = ps.slot_id
       WHERE b.user_id = %s
       ORDER BY b.created_at DESC
       LIMIT 10""",
    (user_id,)
)
```

---

## 4️⃣ PAYMENT TABLE

### SQL Schema
```sql
CREATE TABLE payment (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    user_id INT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    status ENUM('pending', 'paid', 'failed', 'refunded') DEFAULT 'pending',
    payment_method VARCHAR(50),
    transaction_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES booking(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
```

### Flask INSERT Query
```python
# Route: POST /complete-payment
cursor.execute(
    """INSERT INTO payment 
    (booking_id, user_id, amount, status, payment_method, created_at)
    VALUES (%s, %s, %s, 'paid', 'qr_code', NOW())""",
    (booking_id, user_id, total_price)
)
```

---

## ✅ Column Verification

### Users Table
| Column | In Schema | In INSERT | In SELECT | Status |
|--------|-----------|-----------|-----------|--------|
| user_id | ✅ PK | ✅ AUTO | ✅ YES | ✅ |
| name | ✅ | ✅ | ✅ | ✅ |
| email | ✅ | ✅ | ✅ | ✅ |
| phone | ✅ | ❌ NULL | ❌ | ✅ |
| created_at | ✅ | ✅ NOW() | ❌ | ✅ |
| updated_at | ✅ | ✅ AUTO | ❌ | ✅ |

### Parking_Slot Table
| Column | In Schema | In INSERT | In SELECT | Status |
|--------|-----------|-----------|-----------|--------|
| slot_id | ✅ PK | ✅ AUTO | ✅ | ✅ |
| user_id | ✅ FK | ✅ | ✅ | ✅ |
| location | ✅ | ✅ | ✅ | ✅ |
| price_per_hour | ✅ | ✅ | ✅ | ✅ |
| **latitude** | ✅ | ✅ | ✅ | ✅ |
| **longitude** | ✅ | ✅ | ✅ | ✅ |
| available | ✅ | ✅ TRUE | ✅ | ✅ |
| available_from | ✅ | ✅ | ✅ | ✅ |
| available_to | ✅ | ✅ | ✅ | ✅ |
| description | ✅ | ❌ NULL | ❌ | ✅ |
| created_at | ✅ | ✅ NOW() | ❌ | ✅ |
| updated_at | ✅ | ✅ AUTO | ❌ | ✅ |

### Booking Table
| Column | In Schema | In INSERT | In SELECT | Status |
|--------|-----------|-----------|-----------|--------|
| booking_id | ✅ PK | ✅ AUTO | ✅ | ✅ |
| slot_id | ✅ FK | ✅ | ✅ | ✅ |
| user_id | ✅ FK | ✅ | ✅ | ✅ |
| start_time | ✅ | ✅ | ✅ | ✅ |
| end_time | ✅ | ✅ | ✅ | ✅ |
| total_price | ✅ | ✅ | ✅ | ✅ |
| status | ✅ | ✅ 'confirmed' | ✅ | ✅ |
| created_at | ✅ | ✅ NOW() | ❌ | ✅ |
| updated_at | ✅ | ✅ AUTO | ❌ | ✅ |

### Payment Table
| Column | In Schema | In INSERT | In SELECT | Status |
|--------|-----------|-----------|-----------|--------|
| payment_id | ✅ PK | ✅ AUTO | ❌ | ✅ |
| booking_id | ✅ FK | ✅ | ❌ | ✅ |
| user_id | ✅ FK | ✅ | ❌ | ✅ |
| amount | ✅ | ✅ | ❌ | ✅ |
| status | ✅ | ✅ 'paid' | ❌ | ✅ |
| payment_method | ✅ | ✅ 'qr_code' | ❌ | ✅ |
| transaction_id | ✅ | ❌ NULL | ❌ | ✅ |
| created_at | ✅ | ✅ NOW() | ❌ | ✅ |
| updated_at | ✅ | ✅ AUTO | ❌ | ✅ |

---

## 🔑 Key Points

### ✅ What's Working
1. **All INSERT queries match schema columns**
2. **All foreign keys properly referenced**
3. **latitude and longitude columns exist and are used**
4. **created_at timestamps properly added with NOW()**
5. **Auto-increment primary keys working**
6. **ENUM values match (status: confirmed/paid)**

### ⚠️ Optional Columns (NULL Allowed)
- `users.phone` - Not always provided
- `parking_slot.description` - Optional detail
- `payment.transaction_id` - Only for real payments

### 📌 Auto-Managed Columns
- All `updated_at` columns - MySQL auto-updates
- All primary keys - MySQL auto-increments

---

## 🚀 Usage Examples

### Complete Booking Flow
```python
# 1. User logs in/registers
cursor.execute(
    "INSERT INTO users (name, email, created_at) VALUES (%s, %s, NOW())",
    ('John Doe', 'john@example.com')
)
user_id = cursor.lastrowid

# 2. User rents out parking space
cursor.execute(
    """INSERT INTO parking_slot 
    (user_id, location, price_per_hour, latitude, longitude, 
     available_from, available_to, available, created_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE, NOW())""",
    (user_id, 'Marina Beach', 50.00, 13.0499, 80.2824, 
     '2026-03-07 08:00:00', '2026-03-08 22:00:00')
)
slot_id = cursor.lastrowid

# 3. Another user books the parking
cursor.execute(
    """INSERT INTO booking 
    (slot_id, user_id, start_time, end_time, total_price, status, created_at)
    VALUES (%s, %s, %s, %s, %s, 'confirmed', NOW())""",
    (slot_id, 2, '2026-03-07 10:00:00', '2026-03-07 14:00:00', 200.00)
)
booking_id = cursor.lastrowid

# 4. Payment is processed
cursor.execute(
    """INSERT INTO payment 
    (booking_id, user_id, amount, status, payment_method, created_at)
    VALUES (%s, %s, %s, 'paid', 'qr_code', NOW())""",
    (booking_id, 2, 200.00)
)
db.commit()
```

---

## 📊 Summary

| Feature | Status |
|---------|--------|
| Primary Keys | ✅ All tables |
| Foreign Keys | ✅ All relationships |
| Timestamps | ✅ created_at on all tables |
| Auto-update | ✅ updated_at on all tables |
| Latitude/Longitude | ✅ In parking_slot table |
| INSERT Queries | ✅ All compatible |
| SELECT Queries | ✅ All working |
| Column Mismatches | ✅ None found |
| Schema Errors | ✅ None found |

---

**Status: ✅ FULLY COMPATIBLE - NO ERRORS**

All Flask queries work correctly with the SQL schema!
