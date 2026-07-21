from config import db, cursor

# Add columns - MySQL compatible version (without IF NOT EXISTS)
print("Adding new columns to parking_slot table...")

columns_to_add = [
    ("name", "VARCHAR(255)"),
    ("parking_type", "VARCHAR(50)"),
    ("area", "VARCHAR(100)"),
    ("address", "TEXT")
]

cursor.execute("SHOW COLUMNS FROM parking_slot")
existing_columns = {row[0] for row in cursor.fetchall()}

for col_name, col_type in columns_to_add:
    if col_name not in existing_columns:
        stmt = f"ALTER TABLE parking_slot ADD COLUMN {col_name} {col_type}"
        try:
            cursor.execute(stmt)
            print(f"✓ Added '{col_name}' column")
        except Exception as e:
            print(f"Error adding {col_name}: {e}")
    else:
        print(f"• '{col_name}' column already exists")

db.commit()
print("\nSchema update completed!")

# Verify columns
cursor.execute("SHOW COLUMNS FROM parking_slot")
print("\nCurrent columns in parking_slot:")
for row in cursor.fetchall():
    print(f"  - {row[0]}")
