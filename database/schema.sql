-- ParkShare+ schema. Created by: python setup_db.py
-- All times are stored as Chennai local time (Asia/Kolkata).

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    phone VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS spaces (
    space_id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL,
    title VARCHAR(100) NOT NULL,
    address VARCHAR(255) NOT NULL,
    area VARCHAR(60) NOT NULL,
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL,
    price_per_hour DECIMAL(7, 2) NOT NULL,
    capacity SMALLINT NOT NULL DEFAULT 1,
    largest_vehicle ENUM('bike', 'car', 'suv') NOT NULL DEFAULT 'car',
    open_minute SMALLINT NOT NULL DEFAULT 0,      -- minutes after midnight
    close_minute SMALLINT NOT NULL DEFAULT 1440,  -- 0 and 1440 means open 24 hours
    covered BOOLEAN NOT NULL DEFAULT FALSE,
    cctv BOOLEAN NOT NULL DEFAULT FALSE,
    guarded BOOLEAN NOT NULL DEFAULT FALSE,
    ev_charging BOOLEAN NOT NULL DEFAULT FALSE,
    notes VARCHAR(400),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_position (is_active, latitude, longitude)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    space_id INT NOT NULL,
    user_id INT NOT NULL,
    vehicle_type ENUM('bike', 'car', 'suv') NOT NULL,
    vehicle_number VARCHAR(15) NOT NULL,
    starts_at DATETIME NOT NULL,
    ends_at DATETIME NOT NULL,
    total_price DECIMAL(9, 2) NOT NULL,
    status ENUM('confirmed', 'cancelled') NOT NULL DEFAULT 'confirmed',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (space_id) REFERENCES spaces(space_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_overlap (space_id, status, starts_at, ends_at),
    INDEX idx_user (user_id, starts_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ratings (
    booking_id INT PRIMARY KEY,
    space_id INT NOT NULL,
    stars TINYINT NOT NULL,
    comment VARCHAR(300),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (space_id) REFERENCES spaces(space_id) ON DELETE CASCADE,
    INDEX idx_space (space_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
