from config import db, cursor


def has_column(table_name, column_name):
    cursor.execute(f"SHOW COLUMNS FROM {table_name} LIKE %s", (column_name,))
    return cursor.fetchone() is not None


if not has_column("parking_slot", "city"):
    cursor.execute("ALTER TABLE parking_slot ADD COLUMN city VARCHAR(120) NULL")

if not has_column("booking", "user_id"):
    cursor.execute("ALTER TABLE booking ADD COLUMN user_id INT NULL")

if not has_column("booking", "total_price"):
    cursor.execute("ALTER TABLE booking ADD COLUMN total_price DECIMAL(10,2) NULL")

if not has_column("booking", "booking_status"):
    cursor.execute(
        """ALTER TABLE booking
        ADD COLUMN booking_status ENUM('pending','confirmed','completed','cancelled')
        DEFAULT 'confirmed'"""
    )

if has_column("booking", "driver_id") and has_column("booking", "user_id"):
    cursor.execute("UPDATE booking SET user_id = driver_id WHERE user_id IS NULL")

db.commit()
print("schema-updated")
