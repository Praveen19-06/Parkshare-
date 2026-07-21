from config import db, cursor
from datetime import datetime, timedelta

print("Testing payment flow with fixed booking/payment insertion...\n")

# Get a test user
cursor.execute("SELECT user_id FROM users LIMIT 1")
result = cursor.fetchone()
if result:
    user_id = result[0]
    print(f"✓ Using user_id: {user_id}")
else:
    print("No users found, creating test user...")
    cursor.execute("INSERT INTO users (name, email) VALUES (%s, %s)", ("Test User", "test@example.com"))
    db.commit()
    user_id = cursor.lastrowid
    print(f"✓ Created user_id: {user_id}")

# Get a test parking slot
cursor.execute("SELECT slot_id, price_per_hour FROM parking_slot WHERE name IS NOT NULL LIMIT 1")
slot = cursor.fetchone()
if slot:
    slot_id, price = slot[0], slot[1]
    print(f"✓ Using slot_id: {slot_id}, price: ₹{price}/hour")
else:
    print("No parking slots found")
    exit(1)

# Simulate booking data
start_time = datetime.now()
end_time = start_time + timedelta(hours=2)
duration = 2
total_price = price * duration

print(f"\nTest Booking Details:")
print(f"  Start: {start_time}")
print(f"  End: {end_time}")
print(f"  Duration: {duration} hours")
print(f"  Total Price: ₹{total_price}")

# Test the INSERT statements
print("\n--- Testing INSERT Statements ---\n")

try:
    # Test booking insert
    print("1. Testing booking INSERT (driver_id)...")
    cursor.execute("""
        INSERT INTO booking (slot_id, driver_id, start_time, end_time)
        VALUES (%s, %s, %s, %s)
    """, (slot_id, user_id, start_time, end_time))
    booking_id = cursor.lastrowid
    print(f"   ✓ Booking inserted: ID {booking_id}")
    
    # Test payment insert
    print("2. Testing payment INSERT...")
    cursor.execute("""
        INSERT INTO payment (booking_id, amount, payment_method, payment_status)
        VALUES (%s, %s, 'GPAY', 'SUCCESS')
    """, (booking_id, total_price))
    payment_id = cursor.lastrowid
    print(f"   ✓ Payment inserted: ID {payment_id}")
    
    db.commit()
    print("\n✓ All inserts successful! Payment flow is fixed.")
    
    # Verify the data
    print("\n--- Verification ---\n")
    cursor.execute("SELECT * FROM booking WHERE booking_id = %s", (booking_id,))
    booking = cursor.fetchone()
    print(f"Booking record: {booking}")
    
    cursor.execute("SELECT * FROM payment WHERE payment_id = %s", (payment_id,))
    payment = cursor.fetchone()
    print(f"Payment record: {payment}")
    
except Exception as e:
    print(f"   ✗ Error: {e}")
    db.rollback()
