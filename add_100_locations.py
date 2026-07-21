from config import db, cursor
import random

print("Generating 100+ parking locations across Chennai...")

cursor.execute("SHOW COLUMNS FROM parking_slot")
slot_columns = {row[0] for row in cursor.fetchall()}
owner_column = "user_id" if "user_id" in slot_columns else "owner_id"

# Extended list of Chennai areas with coordinates
areas = [
    ("T Nagar", 13.0827, 80.2707),
    ("Velachery", 12.9689, 80.2197),
    ("Tambaram", 12.9252, 80.1403),
    ("Urappakkam", 12.8345, 80.1389),
    ("Guduvanchery", 12.8681, 80.1531),
    ("Anna Nagar", 13.1069, 80.1970),
    ("Adyar", 13.0047, 80.2414),
    ("OMR", 12.8827, 80.2274),
    ("Sholinganallur", 12.9078, 80.2369),
    ("Chromepet", 13.0042, 80.1853),
    ("Perungalathur", 12.9289, 80.1097),
    ("Besant Nagar", 13.0185, 80.2543),
    ("Pallavaram", 12.9659, 80.0967),
    ("Medavakkam", 12.9489, 80.1764),
    ("Navalur", 12.8208, 80.2314),
    ("Guindy", 13.0010, 80.2247),
    ("Mylapore", 13.0331, 80.2714),
    ("Thiruvanmiyur", 12.9897, 80.2729),
    ("Palavakkam", 12.9964, 80.2704),
    ("Injambakkam", 12.9740, 80.2844),
    ("Mahabalipuram", 12.6269, 80.1927),
    ("Kancheepuram", 12.8342, 79.7198),
    ("Thiruvallur", 13.1288, 79.9105),
    ("Sriperumbudur", 12.9691, 79.9164),
    ("Ranipet", 12.9231, 79.8855),
    ("Poonamallee", 13.1159, 80.1265),
    ("Tiruvallur", 13.1288, 79.9105),
    ("DLF IT Park", 12.8830, 80.2240),
    ("Kelambakkam", 12.8670, 80.1950),
    ("Vandalur", 12.8925, 80.1314),
    ("Chengalpattu", 12.6753, 80.1968),
    ("Koyambedu", 13.0525, 80.2124),
    ("Kodambakkam", 13.0333, 80.2241),
    ("Madras University", 13.0618, 80.2279),
    ("Chetpet", 13.0747, 80.2316),
    ("Nungambakkam", 13.0526, 80.2355),
    ("Kilpauk", 13.0787, 80.2379),
    ("Egmore", 13.1939, 80.2420),
    ("Chennai Central", 13.1126, 80.1809),
]

parking_types = ["Apartment", "Office", "Mall Parking", "Hospital", "College", "Metro Parking", "Public", "Private Lot"]

apartment_names = ["Meadows", "Greens", "Gardens", "Complex", "Heights", "Towers", "Residency", "Enclave", "Apartments", "Housing"]
business_names = ["Tech Park", "Business Plaza", "Corporate Park", "IT Hub", "Office Complex", "Trade Center", "Business Center"]
mall_names = ["Shopping Center", "Shopping Mall", "Mall", "Shopping Complex", "Retail Center", "Market Complex"]
hospital_names = ["Medical Center", "Hospital", "Clinic", "Health Center", "Medical Complex", "Care Center"]
public_names = ["Bus Stand", "Station", "Community", "Public Lot", "Street Parking", "Market"]

parking_data = []
owner_ids = [1, 2, 3]

random.seed(42)

slot_count = 0
for area, base_lat, base_lng in areas:
    # Generate 2-3 parking slots per area to get 100+
    num_slots = random.randint(2, 4)
    
    for i in range(num_slots):
        # Randomize coordinates slightly around the area center
        lat = base_lat + random.uniform(-0.015, 0.015)
        lng = base_lng + random.uniform(-0.015, 0.015)
        
        # Pick a random parking type
        ptype = random.choice(parking_types)
        owner = random.choice(owner_ids)
        
        # Generate name based on type
        if ptype == "Apartment":
            name = f"{random.choice(apartment_names)} {ptype}"
        elif ptype == "Office":
            name = f"{random.choice(business_names)}"
        elif ptype == "Mall Parking":
            name = f"{area} {random.choice(mall_names)}"
        elif ptype == "Hospital":
            name = f"{area} {random.choice(hospital_names)}"
        elif ptype == "College":
            name = f"{area} College"
        elif ptype == "Metro Parking":
            name = f"{area} Station Parking"
        elif ptype == "Public":
            name = f"{area} {random.choice(public_names)}"
        else:  # Private Lot
            name = f"{area} Private Lot {i+1}"
        
        # Price varies by type
        price_map = {
            "Apartment": random.randint(40, 60),
            "Office": random.randint(55, 85),
            "Mall Parking": random.randint(50, 80),
            "Hospital": random.randint(50, 70),
            "College": random.randint(30, 50),
            "Metro Parking": random.randint(40, 60),
            "Public": random.randint(20, 40),
            "Private Lot": random.randint(30, 60),
        }
        price = price_map.get(ptype, 40)
        
        address = f"{area}, Chennai"
        
        parking_data.append((owner, name, ptype, area, address, name, price, lat, lng))
        slot_count += 1

print(f"Generated {len(parking_data)} parking records")

# Insert data
success = 0
for owner_id, name, parking_type, area, address, location, price, lat, lng in parking_data:
    stmt = f"""
        INSERT INTO parking_slot ({owner_column}, name, parking_type, area, address, location, price_per_hour, latitude, longitude)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(stmt, (owner_id, name, parking_type, area, address, location, price, lat, lng))
        success += 1
    except Exception as e:
        print(f"Error: {e}")

db.commit()

print(f"✓ Successfully inserted {success} parking locations!\n")

# Verify
cursor.execute("SELECT COUNT(*) FROM parking_slot")
total = cursor.fetchone()[0]
print(f"Total parking slots in database: {total}")

print("\nRecent additions:")
cursor.execute("SELECT slot_id, name, parking_type, area, price_per_hour FROM parking_slot WHERE name IS NOT NULL ORDER BY slot_id DESC LIMIT 15")
for row in cursor.fetchall():
    print(f"  {row[0]}. {row[1]} ({row[2]}) - {row[3]} - ₹{row[4]}/hour")

# Statistics
print("\n=== Statistics ===")
cursor.execute("SELECT parking_type, COUNT(*) FROM parking_slot WHERE name IS NOT NULL GROUP BY parking_type ORDER BY COUNT(*) DESC")
print("\nParking Types:")
for ptype, count in cursor.fetchall():
    print(f"  {ptype}: {count}")

cursor.execute("SELECT area, COUNT(*) FROM parking_slot WHERE name IS NOT NULL GROUP BY area ORDER BY COUNT(*) DESC")
print("\nTop Areas:")
for area, count in cursor.fetchall():
    print(f"  {area}: {count}")

cursor.execute("SELECT MIN(price_per_hour), MAX(price_per_hour), AVG(price_per_hour) FROM parking_slot WHERE name IS NOT NULL")
min_p, max_p, avg_p = cursor.fetchone()
print(f"\nPrice Stats: ₹{min_p} - ₹{max_p}/hour (avg: ₹{avg_p:.0f}/hour)")
