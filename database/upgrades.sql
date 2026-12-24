-- Changes made after the first version. Created by: python setup_db.py
-- Every statement only adds something, and is skipped if it is already there,
-- so this is safe to run again on a database that holds real data.

ALTER TABLE users ADD COLUMN role ENUM('user', 'admin') NOT NULL DEFAULT 'user';
ALTER TABLE users ADD COLUMN session_version INT NOT NULL DEFAULT 1;

ALTER TABLE spaces ADD COLUMN description VARCHAR(1500);
ALTER TABLE spaces ADD COLUMN city VARCHAR(60) NOT NULL DEFAULT 'Chennai';
ALTER TABLE spaces ADD COLUMN pincode CHAR(6);
ALTER TABLE spaces ADD COLUMN parking_type ENUM('driveway', 'garage', 'basement', 'lot', 'shed') NOT NULL DEFAULT 'driveway';
ALTER TABLE spaces ADD COLUMN indoor BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE spaces ADD COLUMN step_free BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE spaces ADD COLUMN max_height_cm SMALLINT;
ALTER TABLE spaces ADD COLUMN max_length_cm SMALLINT;
ALTER TABLE spaces ADD COLUMN open_days TINYINT UNSIGNED NOT NULL DEFAULT 127;  -- one bit per day, Monday = 1
ALTER TABLE spaces ADD COLUMN min_minutes SMALLINT NOT NULL DEFAULT 30;
ALTER TABLE spaces ADD COLUMN max_hours SMALLINT NOT NULL DEFAULT 72;
ALTER TABLE spaces ADD COLUMN notice_minutes SMALLINT NOT NULL DEFAULT 0;
ALTER TABLE spaces ADD COLUMN price_per_day DECIMAL(8, 2);
ALTER TABLE spaces ADD COLUMN price_overnight DECIMAL(8, 2);
ALTER TABLE spaces ADD COLUMN extra_fee DECIMAL(7, 2) NOT NULL DEFAULT 0;
ALTER TABLE spaces ADD COLUMN is_blocked BOOLEAN NOT NULL DEFAULT FALSE;  -- set by an admin

ALTER TABLE bookings MODIFY COLUMN status ENUM('confirmed', 'cancelled', 'pending', 'expired') NOT NULL DEFAULT 'confirmed';
ALTER TABLE bookings ADD COLUMN hold_expires_at DATETIME;
ALTER TABLE bookings ADD COLUMN parking_charge DECIMAL(9, 2);
ALTER TABLE bookings ADD COLUMN discount DECIMAL(9, 2) NOT NULL DEFAULT 0;
ALTER TABLE bookings ADD COLUMN platform_fee DECIMAL(9, 2) NOT NULL DEFAULT 0;
ALTER TABLE bookings ADD COLUMN tax DECIMAL(9, 2) NOT NULL DEFAULT 0;
ALTER TABLE bookings ADD COLUMN owner_amount DECIMAL(9, 2);  -- what the owner earns
ALTER TABLE bookings ADD COLUMN coupon_code VARCHAR(20);
ALTER TABLE bookings ADD COLUMN pay_method ENUM('online', 'arrival') NOT NULL DEFAULT 'arrival';
ALTER TABLE bookings ADD COLUMN pass_token CHAR(32) UNIQUE;
ALTER TABLE bookings ADD COLUMN checked_in_at DATETIME;

CREATE TABLE IF NOT EXISTS space_photos (
    photo_id INT AUTO_INCREMENT PRIMARY KEY,
    space_id INT NOT NULL,
    filename VARCHAR(40) NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (space_id) REFERENCES spaces(space_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS space_closures (
    space_id INT NOT NULL,
    day DATE NOT NULL,
    PRIMARY KEY (space_id, day),
    FOREIGN KEY (space_id) REFERENCES spaces(space_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- One row per booking that is paid online. The unique keys stop a payment counting twice.
CREATE TABLE IF NOT EXISTS payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL UNIQUE,
    gateway_order_id VARCHAR(40) NOT NULL UNIQUE,
    gateway_payment_id VARCHAR(40) UNIQUE,
    amount DECIMAL(9, 2) NOT NULL,
    status ENUM('created', 'failed', 'paid', 'refund_pending', 'refunded') NOT NULL DEFAULT 'created',
    method VARCHAR(20),
    refund_amount DECIMAL(9, 2) NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS coupons (
    code VARCHAR(20) PRIMARY KEY,
    percent_off TINYINT UNSIGNED NOT NULL,
    max_off DECIMAL(7, 2) NOT NULL,
    expires_on DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS favourites (
    user_id INT NOT NULL,
    space_id INT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, space_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (space_id) REFERENCES spaces(space_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS searches (
    search_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    label VARCHAR(160) NOT NULL,
    params VARCHAR(500) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_searches (user_id, search_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(120) NOT NULL,
    body VARCHAR(400) NOT NULL,
    link VARCHAR(200),
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_notifications (user_id, is_read, notification_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS password_resets (
    token_hash CHAR(64) PRIMARY KEY,
    user_id INT NOT NULL,
    expires_at DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS support_requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    booking_id INT,
    message VARCHAR(1500) NOT NULL,
    reply VARCHAR(1500),
    is_open BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Fill the new booking columns for bookings made before they existed.
UPDATE bookings SET parking_charge = total_price, owner_amount = total_price WHERE parking_charge IS NULL;
UPDATE bookings SET owner_amount = 0 WHERE status = 'cancelled' AND pay_method = 'arrival';
UPDATE bookings SET pass_token = LOWER(HEX(RANDOM_BYTES(16))) WHERE pass_token IS NULL;
