-- ParkShare+ recovery script
-- Use this when the parkshare database or its tables were dropped accidentally.

CREATE DATABASE IF NOT EXISTS parkshare;
USE parkshare;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS parking_ratings;
DROP TABLE IF EXISTS payment;
DROP TABLE IF EXISTS booking;
DROP TABLE IF EXISTS parking_slot;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE parking_slot (
    slot_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(255),
    parking_type VARCHAR(50) DEFAULT 'Private Lot',
    area VARCHAR(100),
    address TEXT,
    city VARCHAR(120),
    location VARCHAR(255) NOT NULL,
    price_per_hour DECIMAL(10, 2) NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(10, 8) NOT NULL,
    available BOOLEAN DEFAULT TRUE,
    available_from DATETIME,
    available_to DATETIME,
    booking_capacity INT NOT NULL DEFAULT 10,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_available (available),
    INDEX idx_user_id (user_id)
);

CREATE TABLE booking (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    slot_id INT NOT NULL,
    user_id INT NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    booking_status ENUM('pending', 'confirmed', 'completed', 'cancelled') DEFAULT 'confirmed',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (slot_id) REFERENCES parking_slot(slot_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_slot_id (slot_id),
    INDEX idx_booking_status (booking_status)
);

CREATE TABLE payment (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    user_id INT NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    status ENUM('pending', 'paid', 'failed', 'refunded') DEFAULT 'paid',
    payment_method VARCHAR(50),
    transaction_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES booking(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_booking_id (booking_id)
);

INSERT INTO users (name, email, phone) VALUES
('John Doe', 'john@example.com', '9876543210'),
('Jane Smith', 'jane@example.com', '9876543211'),
('Raj Kumar', 'raj@example.com', '9876543212');

INSERT INTO parking_slot (user_id, name, parking_type, area, address, city, location, price_per_hour, latitude, longitude, available, available_from, available_to) VALUES
(1, 'T Nagar Parking Lot', 'Public', 'T Nagar', 'T Nagar, Chennai', 'Chennai', 'T Nagar', 50.00, 13.08270000, 80.27070000, TRUE, '2026-03-07 06:00:00', '2026-03-08 20:00:00'),
(2, 'Marina Beach Parking', 'Public', 'Marina Beach', 'Marina Beach, Chennai', 'Chennai', 'Marina Beach', 40.00, 13.04990000, 80.28240000, TRUE, '2026-03-07 08:00:00', '2026-03-08 22:00:00'),
(1, 'Egmore Station Parking', 'Metro Parking', 'Egmore', 'Egmore, Chennai', 'Chennai', 'Egmore Station', 35.00, 13.19390000, 80.24200000, TRUE, '2026-03-07 07:00:00', '2026-03-08 21:00:00');
