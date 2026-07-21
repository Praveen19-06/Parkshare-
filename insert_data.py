from config import db, cursor

print("Inserting 50+ realistic parking locations...")

cursor.execute("SHOW COLUMNS FROM parking_slot")
slot_columns = {row[0] for row in cursor.fetchall()}
owner_column = "user_id" if "user_id" in slot_columns else "owner_id"

# Parking data - using only existing columns
parking_data = [
    # T Nagar
    (1, "Green Meadows Apartment Parking", "Apartment", "T Nagar", "Green Meadows Complex, Ritherdon Road, T Nagar", "T Nagar", 45, 13.0827, 80.2707),
    (2, "T Nagar Metro Station Car Park", "Metro Parking", "T Nagar", "Near T Nagar Metro Station", "T Nagar Metro Parking", 50, 13.0835, 80.2715),
    (3, "Pondy Bazaar Shopping Mall Parking", "Mall Parking", "T Nagar", "Pondy Bazaar Commercial Complex", "T Nagar", 60, 13.0820, 80.2700),
    
    # Velachery
    (1, "Velachery Business Plaza Parking", "Office", "Velachery", "Business Plaza, Velachery Main Road", "Velachery", 55, 12.9689, 80.2197),
    (2, "Velachery Residential Complex", "Apartment", "Velachery", "Velachery Housing Complex", "Velachery", 35, 12.9695, 80.2205),
    (3, "Velachery Public Parking Lot", "Public", "Velachery", "Open Parking Lot near Velachery Bus Stand", "Velachery", 30, 12.9680, 80.2190),
    
    # Tambaram
    (2, "Tambaram Station Parking Complex", "Metro Parking", "Tambaram", "Near Tambaram Railway Station", "Tambaram", 40, 12.9252, 80.1403),
    (1, "Tambaram Shopping Center Parking", "Mall Parking", "Tambaram", "Tambaram Shopping Center, Main Road", "Tambaram", 50, 12.9260, 80.1410),
    (3, "Tambaram Private Parking Lot", "Private Lot", "Tambaram", "Private Lot near Tambaram Market", "Tambaram", 25, 12.9245, 80.1395),
    
    # Urappakkam
    (2, "Urappakkam Residential Parking", "Apartment", "Urappakkam", "Urappakkam Apartment Complex, Main Road", "Urappakkam", 40, 12.8345, 80.1389),
    (1, "Urappakkam Public Lot A", "Public", "Urappakkam", "Public Parking near Urappakkam Bus Stand", "Urappakkam", 20, 12.8350, 80.1395),
    (3, "Urappakkam Auto Parking Hub", "Private Lot", "Urappakkam", "Multi-Story Parking, Urappakkam", "Urappakkam", 35, 12.8340, 80.1385),
    
    # Guduvanchery
    (1, "Guduvanchery Tech Park Parking", "Office", "Guduvanchery", "Tech Park Complex, Guduvanchery", "Guduvanchery", 60, 12.8681, 80.1531),
    (2, "Guduvanchery Hospital Parking", "Hospital", "Guduvanchery", "Guduvanchery Medical Center", "Guduvanchery", 50, 12.8690, 80.1540),
    (3, "Guduvanchery Private Lot B", "Private Lot", "Guduvanchery", "Private Parking Space, Main Road", "Guduvanchery", 30, 12.8675, 80.1525),
    
    # Anna Nagar
    (2, "Anna Nagar Apartment Complex Parking", "Apartment", "Anna Nagar", "Anna Nagar Housing Complex", "Anna Nagar", 50, 13.1069, 80.1970),
    (1, "Anna Nagar Trade Center Parking", "Office", "Anna Nagar", "Anna Nagar Trade Center", "Anna Nagar", 65, 13.1075, 80.1980),
    (3, "Anna Nagar Public Parking Lot", "Public", "Anna Nagar", "Public Parking near Annanagar Metro", "Anna Nagar", 35, 13.1060, 80.1960),
    
    # Adyar
    (1, "Adyar Residential Parking", "Apartment", "Adyar", "Adyar Apartment Complex", "Adyar", 45, 13.0047, 80.2414),
    (2, "Adyar Mall Parking Complex", "Mall Parking", "Adyar", "Adyar Shopping Center", "Adyar", 55, 13.0055, 80.2425),
    (3, "Adyar Private Parking Lot", "Private Lot", "Adyar", "Private Parking Space, TTK Road", "Adyar", 40, 13.0040, 80.2405),
    
    # OMR
    (2, "OMR Tech Hub Office Parking", "Office", "OMR", "Tech Hub Complex, OMR", "OMR", 70, 12.8827, 80.2274),
    (1, "OMR Mall Parking", "Mall Parking", "OMR", "OMR Shopping Mall Complex", "OMR", 60, 12.8835, 80.2285),
    (3, "OMR Residential Parking", "Apartment", "OMR", "OMR Apartment Towers", "OMR", 50, 12.8820, 80.2265),
    
    # Sholinganallur
    (1, "Sholinganallur Hospital Parking", "Hospital", "Sholinganallur", "Sholinganallur Medical Center", "Sholinganallur", 55, 12.9078, 80.2369),
    (2, "Sholinganallur Apartment Parking", "Apartment", "Sholinganallur", "Sholinganallur Housing Complex", "Sholinganallur", 45, 12.9085, 80.2375),
    (3, "Sholinganallur Public Parking", "Public", "Sholinganallur", "Public Lot near Main Road", "Sholinganallur", 30, 12.9070, 80.2360),
    
    # Chromepet
    (2, "Chromepet Business Center Parking", "Office", "Chromepet", "Chromepet Business Center", "Chromepet", 60, 13.0042, 80.1853),
    (1, "Chromepet Market Parking", "Public", "Chromepet", "Public Parking near Chromepet Market", "Chromepet", 25, 13.0050, 80.1860),
    (3, "Chromepet Apartment Parking", "Apartment", "Chromepet", "Chromepet Residential Complex", "Chromepet", 45, 13.0035, 80.1845),
    
    # Perungalathur
    (1, "Perungalathur Hospital Parking", "Hospital", "Perungalathur", "Perungalathur Multi Specialty Hospital", "Perungalathur", 60, 12.9289, 80.1097),
    (2, "Perungalathur Station Parking", "Metro Parking", "Perungalathur", "Near Perungalathur Metro Station", "Perungalathur", 45, 12.9295, 80.1105),
    (3, "Perungalathur Residential Lot", "Private Lot", "Perungalathur", "Private Parking Lot, Main Road", "Perungalathur", 30, 12.9280, 80.1090),
    
    # Besant Nagar
    (2, "Besant Nagar Apartment Parking", "Apartment", "Besant Nagar", "Besant Nagar Housing Society", "Besant Nagar", 55, 13.0185, 80.2543),
    (1, "Besant Nagar Mall Parking", "Mall Parking", "Besant Nagar", "Besant Nagar Shopping Center", "Besant Nagar", 65, 13.0195, 80.2555),
    (3, "Besant Nagar Public Parking", "Public", "Besant Nagar", "Public Parking near Temple", "Besant Nagar", 35, 13.0175, 80.2535),
    
    # Pallavaram
    (1, "Pallavaram Bus Stand Parking", "Public", "Pallavaram", "Public Parking near Bus Terminal", "Pallavaram", 20, 12.9659, 80.0967),
    (2, "Pallavaram Office Complex", "Office", "Pallavaram", "Pallavaram Business Park", "Pallavaram", 55, 12.9670, 80.0980),
    (3, "Pallavaram Residential Parking", "Apartment", "Pallavaram", "Pallavaram Apartment Complex", "Pallavaram", 40, 12.9650, 80.0955),
    
    # Medavakkam
    (2, "Medavakkam College Parking", "College", "Medavakkam", "Medavakkam Engineering College", "Medavakkam", 50, 12.9489, 80.1764),
    (1, "Medavakkam Residential Parking", "Apartment", "Medavakkam", "Medavakkam Housing Apartments", "Medavakkam", 40, 12.9500, 80.1775),
    (3, "Medavakkam Community Parking", "Public", "Medavakkam", "Public Parking Community Space", "Medavakkam", 25, 12.9480, 80.1755),
    
    # Navalur
    (1, "Navalur Apartment Parking", "Apartment", "Navalur", "Navalur Apartment Tower", "Navalur", 45, 12.8208, 80.2314),
    (2, "Navalur Business Park", "Office", "Navalur", "Navalur Commercial Park", "Navalur", 65, 12.8220, 80.2325),
    (3, "Navalur Public Lot", "Public", "Navalur", "Public Parking Space Navalur", "Navalur", 30, 12.8200, 80.2305),
    
    # T Nagar Additional
    (1, "T Nagar Hotel Parking", "Private Lot", "T Nagar", "T Nagar Hotel Complex, Downtown", "T Nagar", 75, 13.0832, 80.2712),
    (3, "Ritherdon Road Private Parking", "Private Lot", "T Nagar", "Private Lot on Ritherdon Road", "T Nagar", 55, 13.0822, 80.2695),
    
    # Velachery Additional
    (2, "Velachery Hospital Parking", "Hospital", "Velachery", "Velachery Medical Center", "Velachery", 60, 12.9700, 80.2210),
    (1, "Velachery IT Park Parking", "Office", "Velachery", "Velachery IT Hub", "Velachery", 70, 12.9685, 80.2185),
    
    # Tambaram Additional
    (3, "Tambaram Sanatorium Parking", "Hospital", "Tambaram", "Tambaram Sanatorium Hospital", "Tambaram", 55, 12.9268, 80.1418),
    (2, "Tambaram Private Lot Plus", "Private Lot", "Tambaram", "Premium Parking Lot, Tambaram", "Tambaram", 45, 12.9240, 80.1388),
    
    # Anna Nagar Additional
    (1, "Anna Nagar Medical Center Parking", "Hospital", "Anna Nagar", "Anna Nagar Medical Center", "Anna Nagar", 65, 13.1085, 80.1990),
    (3, "Anna Nagar Shopping Mall Lot", "Mall Parking", "Anna Nagar", "Anna Nagar Shopping Destination", "Anna Nagar", 60, 13.1050, 80.1950),
    
    # Adyar Additional
    (2, "Adyar Theater Parking", "Public", "Adyar", "Public Parking near Theater", "Adyar", 40, 13.0035, 80.2400),
    (1, "Adyar Corporate Office Parking", "Office", "Adyar", "Adyar Corporate Park", "Adyar", 75, 13.0060, 80.2430),
    
    # OMR Additional
    (3, "OMR IT Campus Parking", "Office", "OMR", "OMR IT Campus Complex", "OMR", 80, 12.8815, 80.2280),
    (2, "OMR Luxury Mall Parking", "Mall Parking", "OMR", "OMR Luxury Shopping Center", "OMR", 70, 12.8840, 80.2295),
]

success_count = 0
for owner_id, name, parking_type, area, address, location, price, lat, lng in parking_data:
    stmt = f"""
        INSERT INTO parking_slot ({owner_column}, name, parking_type, area, address, location, price_per_hour, latitude, longitude)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(stmt, (owner_id, name, parking_type, area, address, location, price, lat, lng))
        success_count += 1
    except Exception as e:
        print(f"Error inserting {name}: {e}")

db.commit()

print(f"✓ Successfully inserted {success_count} parking locations!\n")

# Verify the data
cursor.execute("SELECT COUNT(*) FROM parking_slot")
total = cursor.fetchone()[0]
print(f"Total parking slots in database: {total}")

print("\nSample parking locations:")
cursor.execute("SELECT slot_id, name, parking_type, area, price_per_hour FROM parking_slot WHERE name IS NOT NULL ORDER BY slot_id DESC LIMIT 10")
for row in cursor.fetchall():
    print(f"  {row[0]}. {row[1]} ({row[2]}) - {row[3]} - ₹{row[4]}/hour")

# Show statistics
print("\nParking Type Distribution:")
cursor.execute("SELECT parking_type, COUNT(*) FROM parking_slot WHERE name IS NOT NULL GROUP BY parking_type ORDER BY COUNT(*) DESC")
for parking_type, count in cursor.fetchall():
    print(f"  {parking_type}: {count} locations")

print("\nLocations by Area:")
cursor.execute("SELECT area, COUNT(*) FROM parking_slot WHERE name IS NOT NULL GROUP BY area ORDER BY COUNT(*) DESC")
for area, count in cursor.fetchall():
    print(f"  {area}: {count} slots")

print("\nPrice Range:")
cursor.execute("SELECT MIN(price_per_hour), MAX(price_per_hour) FROM parking_slot WHERE name IS NOT NULL")
min_price, max_price = cursor.fetchone()
print(f"  ₹{min_price}/hour to ₹{max_price}/hour")
