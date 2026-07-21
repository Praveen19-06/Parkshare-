-- ParkShare+ migration: address fields + richer booking fields
-- Compatible with MySQL versions without ADD COLUMN IF NOT EXISTS.

USE parkshare;

SET @col_exists := (
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'parking_slot' AND column_name = 'address'
);
SET @sql := IF(@col_exists = 0,
    'ALTER TABLE parking_slot ADD COLUMN address VARCHAR(255) NULL',
    'SELECT 1');
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @col_exists := (
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'parking_slot' AND column_name = 'area'
);
SET @sql := IF(@col_exists = 0,
    'ALTER TABLE parking_slot ADD COLUMN area VARCHAR(120) NULL',
    'SELECT 1');
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @col_exists := (
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'parking_slot' AND column_name = 'city'
);
SET @sql := IF(@col_exists = 0,
    'ALTER TABLE parking_slot ADD COLUMN city VARCHAR(120) NULL',
    'SELECT 1');
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @col_exists := (
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'booking' AND column_name = 'user_id'
);
SET @sql := IF(@col_exists = 0,
    'ALTER TABLE booking ADD COLUMN user_id INT NULL',
    'SELECT 1');
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @col_exists := (
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'booking' AND column_name = 'total_price'
);
SET @sql := IF(@col_exists = 0,
    'ALTER TABLE booking ADD COLUMN total_price DECIMAL(10,2) NULL',
    'SELECT 1');
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @col_exists := (
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'booking' AND column_name = 'booking_status'
);
SET @sql := IF(@col_exists = 0,
    "ALTER TABLE booking ADD COLUMN booking_status ENUM('pending', 'confirmed', 'completed', 'cancelled') DEFAULT 'confirmed'",
    'SELECT 1');
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Optional backfill for systems that still use driver_id.
UPDATE booking
SET user_id = driver_id
WHERE user_id IS NULL AND driver_id IS NOT NULL;

-- Optional FK/index for new booking.user_id field.
SET @fk_exists := (
    SELECT COUNT(*)
    FROM information_schema.table_constraints
    WHERE table_schema = DATABASE()
      AND table_name = 'booking'
      AND constraint_name = 'fk_booking_user_id'
);

SET @sql_fk := IF(@fk_exists = 0,
    'ALTER TABLE booking ADD CONSTRAINT fk_booking_user_id FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE',
    'SELECT 1');
PREPARE stmt_fk FROM @sql_fk;
EXECUTE stmt_fk;
DEALLOCATE PREPARE stmt_fk;

CREATE INDEX IF NOT EXISTS idx_booking_user_id ON booking(user_id);
CREATE INDEX IF NOT EXISTS idx_booking_status ON booking(booking_status);
