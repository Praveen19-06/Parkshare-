-- ParkShare+ parking feature enhancements
-- Safe additive migration for availability status capacity and ratings.

USE parkshare;

ALTER TABLE parking_slot
ADD COLUMN IF NOT EXISTS booking_capacity INT NOT NULL DEFAULT 10;

CREATE TABLE IF NOT EXISTS parking_ratings (
	rating_id INT AUTO_INCREMENT PRIMARY KEY,
	booking_id INT NOT NULL,
	slot_id INT NOT NULL,
	user_id INT NOT NULL,
	rating TINYINT NOT NULL,
	comment TEXT,
	created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
	updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
	CONSTRAINT chk_rating_range CHECK (rating BETWEEN 1 AND 5),
	UNIQUE KEY uq_booking_rating (booking_id),
	KEY idx_parking_ratings_slot (slot_id),
	KEY idx_parking_ratings_user (user_id),
	FOREIGN KEY (booking_id) REFERENCES booking(booking_id) ON DELETE CASCADE,
	FOREIGN KEY (slot_id) REFERENCES parking_slot(slot_id) ON DELETE CASCADE,
	FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
