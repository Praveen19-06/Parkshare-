-- ParkShare+ Database Schema

CREATE DATABASE IF NOT EXISTS parkshare;
USE parkshare;

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Parking Slots Table
CREATE TABLE IF NOT EXISTS parking_slot (
    slot_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    location VARCHAR(255) NOT NULL,
    price_per_hour DECIMAL(10, 2) NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(10, 8) NOT NULL,
    available BOOLEAN DEFAULT TRUE,
    available_from DATETIME,
    available_to DATETIME,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_available (available),
    INDEX idx_user_id (user_id)
);

-- Booking Table
CREATE TABLE IF NOT EXISTS booking (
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
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_slot_id (slot_id),
    INDEX idx_status (status)
);

-- Payment Table
CREATE TABLE IF NOT EXISTS payment (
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
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_booking_id (booking_id)
);

-- Sample Users
INSERT INTO users (name, email, phone) VALUES
('John Doe', 'john@example.com', '9876543210'),
('Jane Smith', 'jane@example.com', '9876543211'),
('Raj Kumar', 'raj@example.com', '9876543212');

-- Sample Parking Slots (Chennai Locations with Lat/Long)
INSERT INTO parking_slot (user_id, location, price_per_hour, latitude, longitude, available, available_from, available_to) VALUES
(1, 'T Nagar Parking Lot', 50.00, 13.0827, 80.2707, TRUE, '2026-03-07 06:00:00', '2026-03-08 20:00:00'),
(2, 'Marina Beach Parking', 40.00, 13.0499, 80.2824, TRUE, '2026-03-07 08:00:00', '2026-03-08 22:00:00'),
(1, 'Egmore Station Parking', 35.00, 13.1939, 80.2420, TRUE, '2026-03-07 07:00:00', '2026-03-08 21:00:00'),
(3, 'Mylapore Temple Parking', 45.00, 13.0331, 80.2714, TRUE, '2026-03-07 09:00:00', '2026-03-08 19:00:00'),
(2, 'Velachery Parking', 30.00, 12.9689, 80.2197, TRUE, '2026-03-07 06:30:00', '2026-03-08 23:00:00'),
(1, 'Guindy Park Parking', 25.00, 13.0010, 80.2247, TRUE, '2026-03-07 08:30:00', '2026-03-08 20:30:00'),
(3, 'Besant Nagar Parking', 55.00, 13.0185, 80.2543, TRUE, '2026-03-07 07:00:00', '2026-03-08 22:00:00'),
(2, 'Adyar Parking', 35.00, 13.0047, 80.2414, TRUE, '2026-03-07 06:00:00', '2026-03-08 21:00:00'),
(1, 'Thiruvanmiyur Parking', 40.00, 12.9897, 80.2729, TRUE, '2026-03-07 09:00:00', '2026-03-08 20:00:00'),
(3, 'Tambaram Station Parking', 20.00, 12.9252, 80.1403, TRUE, '2026-03-07 06:00:00', '2026-03-08 23:00:00');
