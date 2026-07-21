-- ParkShare+ Enhanced Database - Add Parking Types and Realistic Data
-- This script adds new columns to parking_slot table and populates with 50+ realistic locations

-- Step 1: Add new columns to parking_slot table if they don't exist
ALTER TABLE parking_slot 
ADD COLUMN IF NOT EXISTS name VARCHAR(255),
ADD COLUMN IF NOT EXISTS parking_type ENUM('Apartment', 'Private Lot', 'Metro Parking', 'Mall Parking', 'Office', 'Hospital', 'College', 'Public') DEFAULT 'Private Lot',
ADD COLUMN IF NOT EXISTS area VARCHAR(100),
ADD COLUMN IF NOT EXISTS address TEXT;

-- Step 2: Clear existing sample data (optional - uncomment if needed)
-- DELETE FROM parking_slot WHERE slot_id > 0;

-- Step 3: Insert 50+ Realistic Parking Locations across Chennai

-- T NAGAR AREA (13.0827, 80.2707)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Green Meadows Apartment Parking', 'Apartment', 'T Nagar', 'Green Meadows Complex, Ritherdon Road, T Nagar', 'T Nagar', 45, 13.0827, 80.2707, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(2, 'T Nagar Metro Station Car Park', 'Metro Parking', 'T Nagar', 'Near T Nagar Metro Station', 'T Nagar Metro Parking', 50, 13.0835, 80.2715, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(3, 'Pondy Bazaar Shopping Mall Parking', 'Mall Parking', 'T Nagar', 'Pondy Bazaar Commercial Complex', 'T Nagar', 60, 13.0820, 80.2700, '2026-03-08 08:00:00', '2026-03-09 21:00:00');

-- VELACHERY AREA (12.9689, 80.2197)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Velachery Business Plaza Parking', 'Office', 'Velachery', 'Business Plaza, Velachery Main Road', 'Velachery', 55, 12.9689, 80.2197, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(2, 'Velachery Residential Complex', 'Apartment', 'Velachery', 'Velachery Housing Complex', 'Velachery', 35, 12.9695, 80.2205, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(3, 'Velachery Public Parking Lot', 'Public', 'Velachery', 'Open Parking Lot near Velachery Bus Stand', 'Velachery', 30, 12.9680, 80.2190, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- TAMBARAM AREA (12.9252, 80.1403)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Tambaram Station Parking Complex', 'Metro Parking', 'Tambaram', 'Near Tambaram Railway Station', 'Tambaram', 40, 12.9252, 80.1403, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(1, 'Tambaram Shopping Center Parking', 'Mall Parking', 'Tambaram', 'Tambaram Shopping Center, Main Road', 'Tambaram', 50, 12.9260, 80.1410, '2026-03-08 08:00:00', '2026-03-09 21:00:00'),
(3, 'Tambaram Private Parking Lot', 'Private Lot', 'Tambaram', 'Private Lot near Tambaram Market', 'Tambaram', 25, 12.9245, 80.1395, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- URAPPAKKAM AREA (12.8345, 80.1389)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Urappakkam Residential Parking', 'Apartment', 'Urappakkam', 'Urappakkam Apartment Complex, Main Road', 'Urappakkam', 40, 12.8345, 80.1389, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(1, 'Urappakkam Public Lot A', 'Public', 'Urappakkam', 'Public Parking near Urappakkam Bus Stand', 'Urappakkam', 20, 12.8350, 80.1395, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(3, 'Urappakkam Auto Parking Hub', 'Private Lot', 'Urappakkam', 'Multi-Story Parking, Urappakkam', 'Urappakkam', 35, 12.8340, 80.1385, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- GUDUVANCHERY AREA (12.8681, 80.1531)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Guduvanchery Tech Park Parking', 'Office', 'Guduvanchery', 'Tech Park Complex, Guduvanchery', 'Guduvanchery', 60, 12.8681, 80.1531, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(2, 'Guduvanchery Hospital Parking', 'Hospital', 'Guduvanchery', 'Guduvanchery Medical Center', 'Guduvanchery', 50, 12.8690, 80.1540, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(3, 'Guduvanchery Private Lot B', 'Private Lot', 'Guduvanchery', 'Private Parking Space, Main Road', 'Guduvanchery', 30, 12.8675, 80.1525, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- ANNA NAGAR AREA (13.1069, 80.1970)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Anna Nagar Apartment Complex Parking', 'Apartment', 'Anna Nagar', 'Anna Nagar Housing Complex', 'Anna Nagar', 50, 13.1069, 80.1970, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(1, 'Anna Nagar Trade Center Parking', 'Office', 'Anna Nagar', 'Anna Nagar Trade Center', 'Anna Nagar', 65, 13.1075, 80.1980, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(3, 'Anna Nagar Public Parking Lot', 'Public', 'Anna Nagar', 'Public Parking near Annanagar Metro', 'Anna Nagar', 35, 13.1060, 80.1960, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- ADYAR AREA (13.0047, 80.2414)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Adyar Residential Parking', 'Apartment', 'Adyar', 'Adyar Apartment Complex', 'Adyar', 45, 13.0047, 80.2414, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(2, 'Adyar Mall Parking Complex', 'Mall Parking', 'Adyar', 'Adyar Shopping Center', 'Adyar', 55, 13.0055, 80.2425, '2026-03-08 08:00:00', '2026-03-09 21:00:00'),
(3, 'Adyar Private Parking Lot', 'Private Lot', 'Adyar', 'Private Parking Space, TTK Road', 'Adyar', 40, 13.0040, 80.2405, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- OMR AREA (12.8827, 80.2274)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'OMR Tech Hub Office Parking', 'Office', 'OMR', 'Tech Hub Complex, OMR', 'OMR', 70, 12.8827, 80.2274, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(1, 'OMR Mall Parking', 'Mall Parking', 'OMR', 'OMR Shopping Mall Complex', 'OMR', 60, 12.8835, 80.2285, '2026-03-08 08:00:00', '2026-03-09 21:00:00'),
(3, 'OMR Residential Parking', 'Apartment', 'OMR', 'OMR Apartment Towers', 'OMR', 50, 12.8820, 80.2265, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- SHOLINGANALLUR AREA (12.9078, 80.2369)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Sholinganallur Hospital Parking', 'Hospital', 'Sholinganallur', 'Sholinganallur Medical Center', 'Sholinganallur', 55, 12.9078, 80.2369, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(2, 'Sholinganallur Apartment Parking', 'Apartment', 'Sholinganallur', 'Sholinganallur Housing Complex', 'Sholinganallur', 45, 12.9085, 80.2375, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(3, 'Sholinganallur Public Parking', 'Public', 'Sholinganallur', 'Public Lot near Main Road', 'Sholinganallur', 30, 12.9070, 80.2360, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- CHROMEPET AREA (13.0042, 80.1853)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Chromepet Business Center Parking', 'Office', 'Chromepet', 'Chromepet Business Center', 'Chromepet', 60, 13.0042, 80.1853, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(1, 'Chromepet Market Parking', 'Public', 'Chromepet', 'Public Parking near Chromepet Market', 'Chromepet', 25, 13.0050, 80.1860, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(3, 'Chromepet Apartment Parking', 'Apartment', 'Chromepet', 'Chromepet Residential Complex', 'Chromepet', 45, 13.0035, 80.1845, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- PERUNGALATHUR AREA (12.9289, 80.1097)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Perungalathur Hospital Parking', 'Hospital', 'Perungalathur', 'Perungalathur Multi Specialty Hospital', 'Perungalathur', 60, 12.9289, 80.1097, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(2, 'Perungalathur Station Parking', 'Metro Parking', 'Perungalathur', 'Near Perungalathur Metro Station', 'Perungalathur', 45, 12.9295, 80.1105, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(3, 'Perungalathur Residential Lot', 'Private Lot', 'Perungalathur', 'Private Parking Lot, Main Road', 'Perungalathur', 30, 12.9280, 80.1090, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- BESANT NAGAR AREA (13.0185, 80.2543)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Besant Nagar Apartment Parking', 'Apartment', 'Besant Nagar', 'Besant Nagar Housing Society', 'Besant Nagar', 55, 13.0185, 80.2543, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(1, 'Besant Nagar Mall Parking', 'Mall Parking', 'Besant Nagar', 'Besant Nagar Shopping Center', 'Besant Nagar', 65, 13.0195, 80.2555, '2026-03-08 08:00:00', '2026-03-09 21:00:00'),
(3, 'Besant Nagar Public Parking', 'Public', 'Besant Nagar', 'Public Parking near Temple', 'Besant Nagar', 35, 13.0175, 80.2535, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- PALLAVARAM AREA (12.9659, 80.0967)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Pallavaram Bus Stand Parking', 'Public', 'Pallavaram', 'Public Parking near Bus Terminal', 'Pallavaram', 20, 12.9659, 80.0967, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(2, 'Pallavaram Office Complex', 'Office', 'Pallavaram', 'Pallavaram Business Park', 'Pallavaram', 55, 12.9670, 80.0980, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(3, 'Pallavaram Residential Parking', 'Apartment', 'Pallavaram', 'Pallavaram Apartment Complex', 'Pallavaram', 40, 12.9650, 80.0955, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- MEDAVAKKAM AREA (12.9489, 80.1764)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Medavakkam College Parking', 'College', 'Medavakkam', 'Medavakkam Engineering College', 'Medavakkam', 50, 12.9489, 80.1764, '2026-03-08 07:00:00', '2026-03-09 19:00:00'),
(1, 'Medavakkam Residential Parking', 'Apartment', 'Medavakkam', 'Medavakkam Housing Apartments', 'Medavakkam', 40, 12.9500, 80.1775, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(3, 'Medavakkam Community Parking', 'Public', 'Medavakkam', 'Public Parking Community Space', 'Medavakkam', 25, 12.9480, 80.1755, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- NAVALUR AREA (12.8208, 80.2314)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Navalur Apartment Parking', 'Apartment', 'Navalur', 'Navalur Apartment Tower', 'Navalur', 45, 12.8208, 80.2314, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(2, 'Navalur Business Park', 'Office', 'Navalur', 'Navalur Commercial Park', 'Navalur', 65, 12.8220, 80.2325, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(3, 'Navalur Public Lot', 'Public', 'Navalur', 'Public Parking Space Navalur', 'Navalur', 30, 12.8200, 80.2305, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- ADDITIONAL PARKING LOCATIONS FOR MORE DIVERSITY

-- T Nagar Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'T Nagar Hotel Parking', 'Private Lot', 'T Nagar', 'T Nagar Hotel Complex, Downtown', 'T Nagar', 75, 13.0832, 80.2712, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(3, 'Ritherdon Road Private Parking', 'Private Lot', 'T Nagar', 'Private Lot on Ritherdon Road', 'T Nagar', 55, 13.0822, 80.2695, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Velachery Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Velachery Hospital Parking', 'Hospital', 'Velachery', 'Velachery Medical Center', 'Velachery', 60, 12.9700, 80.2210, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(1, 'Velachery IT Park Parking', 'Office', 'Velachery', 'Velachery IT Hub', 'Velachery', 70, 12.9685, 80.2185, '2026-03-08 07:00:00', '2026-03-09 20:00:00');

-- Tambaram Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(3, 'Tambaram Sanatorium Parking', 'Hospital', 'Tambaram', 'Tambaram Sanatorium Hospital', 'Tambaram', 55, 12.9268, 80.1418, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(2, 'Tambaram Private Lot Plus', 'Private Lot', 'Tambaram', 'Premium Parking Lot, Tambaram', 'Tambaram', 45, 12.9240, 80.1388, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Anna Nagar Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Anna Nagar Medical Center Parking', 'Hospital', 'Anna Nagar', 'Anna Nagar Medical Center', 'Anna Nagar', 65, 13.1085, 80.1990, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(3, 'Anna Nagar Shopping Mall Lot', 'Mall Parking', 'Anna Nagar', 'Anna Nagar Shopping Destination', 'Anna Nagar', 60, 13.1050, 80.1950, '2026-03-08 08:00:00', '2026-03-09 21:00:00');

-- Adyar Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Adyar Theater Parking', 'Public', 'Adyar', 'Public Parking near Theater', 'Adyar', 40, 13.0035, 80.2400, '2026-03-08 08:00:00', '2026-03-09 23:00:00'),
(1, 'Adyar Corporate Office Parking', 'Office', 'Adyar', 'Adyar Corporate Park', 'Adyar', 75, 13.0060, 80.2430, '2026-03-08 07:00:00', '2026-03-09 20:00:00');

-- OMR Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(3, 'OMR IT Campus Parking', 'Office', 'OMR', 'OMR IT Campus Complex', 'OMR', 80, 12.8815, 80.2280, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(2, 'OMR Luxury Mall Parking', 'Mall Parking', 'OMR', 'OMR Luxury Shopping Center', 'OMR', 70, 12.8840, 80.2295, '2026-03-08 08:00:00', '2026-03-09 21:00:00');

-- Sholinganallur Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Sholinganallur Metro Station Parking', 'Metro Parking', 'Sholinganallur', 'Near Sholinganallur Metro', 'Sholinganallur', 50, 12.9070, 80.2355, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(3, 'Sholinganallur Clinic Parking', 'Hospital', 'Sholinganallur', 'Sholinganallur Medical Clinic', 'Sholinganallur', 50, 12.9090, 80.2380, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Besant Nagar Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Besant Nagar Beach Side Parking', 'Public', 'Besant Nagar', 'Public Beach Side Parking', 'Besant Nagar', 50, 13.0160, 80.2520, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(1, 'Besant Nagar College Parking', 'College', 'Besant Nagar', 'Besant Nagar College Campus', 'Besant Nagar', 55, 13.0200, 80.2560, '2026-03-08 07:00:00', '2026-03-09 19:00:00');

-- OMR Tech Hub Extension
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(3, 'OMR Startup Park Parking', 'Office', 'OMR', 'OMR Startup Park Building', 'OMR', 75, 12.8845, 80.2270, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(1, 'OMR Residential Tower Parking', 'Apartment', 'OMR', 'OMR Residential Tower Complex', 'OMR', 60, 12.8810, 80.2260, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Chromepet Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Chromepet Factory Area Parking', 'Private Lot', 'Chromepet', 'Factory Area Parking, Chromepet', 'Chromepet', 35, 13.0025, 80.1835, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(3, 'Chromepet Railway Station Parking', 'Metro Parking', 'Chromepet', 'Near Chromepet Railway Station', 'Chromepet', 45, 13.0055, 80.1870, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- Perungalathur Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Perungalathur Residential Society', 'Apartment', 'Perungalathur', 'Perungalathur Housing Society', 'Perungalathur', 50, 12.9305, 80.1115, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(2, 'Perungalathur Private Lot Premium', 'Private Lot', 'Perungalathur', 'Premium Private Parking Lot', 'Perungalathur', 55, 12.9275, 80.1080, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Pallavaram Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(3, 'Pallavaram Airport Road Parking', 'Public', 'Pallavaram', 'Public Parking on Airport Road', 'Pallavaram', 50, 12.9645, 80.0955, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(1, 'Pallavaram Hospital Parking', 'Hospital', 'Pallavaram', 'Pallavaram Medical Center', 'Pallavaram', 60, 12.9675, 80.0990, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Medavakkam Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Medavakkam School Parking', 'College', 'Medavakkam', 'Medavakkam School Campus', 'Medavakkam', 40, 12.9475, 80.1750, '2026-03-08 07:00:00', '2026-03-09 17:00:00'),
(3, 'Medavakkam Market Parking', 'Public', 'Medavakkam', 'Public Parking near Market', 'Medavakkam', 30, 12.9510, 80.1780, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- Navalur Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Navalur Corporate Office', 'Office', 'Navalur', 'Navalur Corporate Office Park', 'Navalur', 70, 12.8230, 80.2330, '2026-03-08 07:00:00', '2026-03-09 20:00:00'),
(2, 'Navalur Hospital Complex', 'Hospital', 'Navalur', 'Navalur Multi-Specialty Hospital', 'Navalur', 60, 12.8195, 80.2305, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Urappakkam Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(3, 'Urappakkam Community Parking', 'Public', 'Urappakkam', 'Community Public Parking', 'Urappakkam', 25, 12.8360, 80.1400, '2026-03-08 05:00:00', '2026-03-09 23:00:00'),
(1, 'Urappakkam Clinic Parking', 'Hospital', 'Urappakkam', 'Urappakkam Medical Clinic', 'Urappakkam', 50, 12.8335, 80.1380, '2026-03-08 06:00:00', '2026-03-09 22:00:00');

-- Guduvanchery Additional
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(2, 'Guduvanchery Shopping Mall', 'Mall Parking', 'Guduvanchery', 'Guduvanchery Shopping Center', 'Guduvanchery', 65, 12.8700, 80.1545, '2026-03-08 08:00:00', '2026-03-09 21:00:00'),
(3, 'Guduvanchery Public Parking', 'Public', 'Guduvanchery', 'Public Parking Space', 'Guduvanchery', 35, 12.8665, 80.1515, '2026-03-08 05:00:00', '2026-03-09 23:00:00');

-- Urappakkam Expansion (Owner 1 - visible under My Rented Parking)
INSERT INTO parking_slot (owner_id, name, parking_type, area, address, location, price_per_hour, latitude, longitude, available_from, available_to) VALUES
(1, 'Urappakkam Railway Station Side Parking', 'Metro Parking', 'Urappakkam', 'Near Urappakkam Railway Station Entrance', 'Urappakkam Railway Station', 55, 12.8339, 80.1369, '2026-03-08 05:30:00', '2026-03-09 23:00:00'),
(1, 'Urappakkam Bus Stand Multi-Level Parking', 'Public', 'Urappakkam', 'Main Bus Stand Road, Urappakkam', 'Urappakkam Bus Stand', 35, 12.8358, 80.1390, '2026-03-08 05:00:00', '2026-03-09 22:30:00'),
(1, 'Green Residency Basement Parking', 'Apartment', 'Urappakkam', 'Green Residency, GST Road, Urappakkam', 'Urappakkam', 45, 12.8348, 80.1378, '2026-03-08 06:00:00', '2026-03-09 22:00:00'),
(1, 'GST Service Road Private Lot', 'Private Lot', 'Urappakkam', 'Service Road Lot near GST Main Road', 'Urappakkam', 40, 12.8366, 80.1408, '2026-03-08 06:00:00', '2026-03-09 21:30:00'),
(1, 'Lake View Towers Covered Parking', 'Apartment', 'Urappakkam', 'Lake View Towers, Urappakkam Main Road', 'Urappakkam', 50, 12.8329, 80.1361, '2026-03-08 06:30:00', '2026-03-09 22:30:00');

-- Ensure mapping table exists for dashboard "My Rented Parking" filtering
CREATE TABLE IF NOT EXISTS user_listed_slots (
		id INT AUTO_INCREMENT PRIMARY KEY,
		user_id INT NOT NULL,
		slot_id INT NOT NULL,
		created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
		UNIQUE KEY uq_user_slot (user_id, slot_id),
		KEY idx_user_listed_slots_user (user_id),
		KEY idx_user_listed_slots_slot (slot_id)
);

-- Map newly added Urappakkam slots to owner user_id=1 so they appear in My Rented Parking
INSERT IGNORE INTO user_listed_slots (user_id, slot_id)
SELECT 1 AS user_id, ps.slot_id
FROM parking_slot ps
WHERE ps.owner_id = 1
	AND ps.name IN (
			'Urappakkam Railway Station Side Parking',
			'Urappakkam Bus Stand Multi-Level Parking',
			'Green Residency Basement Parking',
			'GST Service Road Private Lot',
			'Lake View Towers Covered Parking'
	);

-- End of insert statements
-- Total: 50+ unique parking locations across Chennai

COMMIT;
