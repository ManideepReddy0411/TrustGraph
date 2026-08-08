import sqlite3
import random
from datetime import datetime, timedelta
import json
from backend.database import get_db_connection, init_db

def clear_db(conn):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM appeals")
    cursor.execute("DELETE FROM cases")
    cursor.execute("DELETE FROM delivery_events")
    cursor.execute("DELETE FROM orders")
    cursor.execute("DELETE FROM customers")
    cursor.execute("DELETE FROM delivery_partners")
    cursor.execute("DELETE FROM sellers")
    conn.commit()

def seed_data():
    conn = get_db_connection()
    clear_db(conn)
    cursor = conn.cursor()
    
    # -------------------------------------------------------------
    # 1. Normal Sellers
    # -------------------------------------------------------------
    sellers_data = [
        # (id, name, tenure_months, size_tier, rating, status)
        ("S01", "Delhi Electro", 2, "Small", 4.8, "Active"),
        ("S02", "Mumbai Fashions", 1, "Small", 4.5, "Active"),
        ("S03", "Bangalore Books", 18, "Medium", 4.7, "Active"),
        ("S04", "Chennai Spices", 24, "Medium", 4.9, "Active"),
        ("S05", "Kolkata Craft", 8, "Small", 4.2, "Active"),
        ("S06", "Hyderabad Tech", 36, "Large", 4.6, "Active"),
        ("S07", "Pune Apparel", 5, "Small", 4.0, "Active"),
        ("S08", "Jaipur Rugs", 12, "Medium", 4.8, "Active"),
        ("S09", "Surat Silk", 15, "Medium", 4.5, "Active"),
        ("S10", "Goa Souvenirs", 4, "Small", 4.1, "Active")
    ]
    cursor.executemany("INSERT INTO sellers VALUES (?, ?, ?, ?, ?, ?)", sellers_data)
    
    # -------------------------------------------------------------
    # 2. Normal Delivery Partners
    # -------------------------------------------------------------
    dp_data = [
        # (id, name, tenure_months, cohort, status)
        ("D01", "Ramesh Express", 1, "New", "Active"),
        ("D02", "Sita Courier", 14, "Experienced", "Active"),
        ("D03", "Vikram Logistics", 20, "Experienced", "Active"),
        ("D04", "Anil Speed", 2, "New", "Active"),
        ("D05", "Kiran Delivery", 6, "Experienced", "Active")
    ]
    cursor.executemany("INSERT INTO delivery_partners VALUES (?, ?, ?, ?, ?)", dp_data)
    
    # -------------------------------------------------------------
    # 3. Customers
    # -------------------------------------------------------------
    customers_data = [
        # (id, name, status)
        (f"C{i:02d}", f"Customer {i}", "Active") for i in range(1, 21)
    ]
    cursor.executemany("INSERT INTO customers VALUES (?, ?, ?)", customers_data)
    
    # -------------------------------------------------------------
    # 4. Generate Normal Transactions (Orders & Delivery Events)
    # -------------------------------------------------------------
    now = datetime.now()
    order_id_counter = 1000
    
    # Seed 50 normal orders over the last 15 days
    for i in range(50):
        order_id_counter += 1
        order_id = f"T{order_id_counter}"
        
        customer_id = f"C{random.randint(1, 14):02d}"  # C01 to C14 are normal customers
        seller_id = f"S{random.randint(3, 10):02d}"     # S03 to S10 are normal sellers
        dp_id = f"D{random.randint(2, 5):02d}"          # D02 to D05 are normal couriers
        
        amount = round(random.uniform(200.0, 5000.0), 2)
        days_ago = random.randint(1, 15)
        hours_ago = random.randint(1, 23)
        order_time = now - timedelta(days=days_ago, hours=hours_ago)
        
        # Standard delivery events
        status = "Delivered" if days_ago > 2 else "Shipped"
        
        customer_ip = f"103.22.45.{random.randint(10, 250)}"
        device_id = f"DEV-{random.randint(100000, 999999)}"
        shipping_address = f"Street {random.randint(1, 50)}, Area {random.randint(1, 10)}, India"
        
        cursor.execute("""
            INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_id, customer_id, seller_id, dp_id, amount, order_time.isoformat(), status, customer_ip, device_id, shipping_address))
        
        # Add delivery scan events
        ship_time = order_time + timedelta(hours=random.randint(2, 8))
        cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (order_id, "scan", ship_time.isoformat(), 28.61, 77.20, f"DEV-DP-{dp_id}"))
        
        if status == "Delivered":
            deliv_time = ship_time + timedelta(days=random.randint(1, 2))
            cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                           (order_id, "proof_of_delivery", deliv_time.isoformat(), 28.62, 77.21, f"DEV-DP-{dp_id}"))

    # -------------------------------------------------------------
    # 5. Injected Collusion Scenario 1: Self-Ordering Loop (Delhi Electro S01)
    # -------------------------------------------------------------
    # Seller S01 (Delhi Electro) wants to boost rating. They create Customer C15.
    # Both log in from DEV-999 / IP 103.45.67.11
    c15_ip = "103.45.67.11"
    c15_device = "DEV-999"
    
    # Let's write S01's login info (we log this device to S01 in our evidence)
    # 3 self-orders
    for offset in range(3):
        order_id_counter += 1
        order_id = f"T{order_id_counter}"
        order_time = now - timedelta(days=5, hours=offset*2)
        
        cursor.execute("""
            INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_id, "C15", "S01", "D02", 150.0, order_time.isoformat(), "Delivered", c15_ip, c15_device, "Delhi Mall, New Delhi"))
        
        # Normal delivery events
        ship_time = order_time + timedelta(hours=3)
        cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (order_id, "scan", ship_time.isoformat(), 28.65, 77.15, "DEV-DP-D02"))
        
        deliv_time = ship_time + timedelta(hours=6)
        cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (order_id, "proof_of_delivery", deliv_time.isoformat(), 28.65, 77.16, "DEV-DP-D02"))

    # -------------------------------------------------------------
    # 6. Injected Collusion Scenario 2: Merchant-Courier Collusion (S02 & D01)
    # -------------------------------------------------------------
    # Seller S02 (Mumbai Fashions) and Delivery Partner D01 (Ramesh Express)
    # share same IP (192.168.10.55) and Device ID (DEV-888)
    s02_d01_ip = "192.168.10.55"
    s02_d01_device = "DEV-888"
    
    # 2 suspicious transactions with C08 (Priya Patel)
    for offset in range(2):
        order_id_counter += 1
        order_id = f"T{order_id_counter}"
        order_time = now - timedelta(days=2, hours=offset*4)
        
        # Customer C08 orders expensive clothes (12,000 INR)
        cursor.execute("""
            INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_id, "C08", "S02", "D01", 12000.0, order_time.isoformat(), "Returned" if offset == 0 else "Refunded", "103.22.45.88", "DEV-777", "Colaba, Mumbai"))
        
        # Delivery partner scans pickup
        pickup_time = order_time + timedelta(minutes=10)
        cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (order_id, "scan", pickup_time.isoformat(), 18.92, 72.82, s02_d01_device)) # Scanned using D01/S02 device!
        
        # Delivery partner scans delivery 2 minutes later! (Physically impossible)
        delivery_time = pickup_time + timedelta(minutes=2)
        # Lat/Long is S02's warehouse (18.92, 72.82) not Customer's address
        cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (order_id, "proof_of_delivery", delivery_time.isoformat(), 18.92, 72.82, s02_d01_device))

    # -------------------------------------------------------------
    # 7. Injected Collusion Scenario 3: Refund Ring (C16, C17, C18, C19)
    # -------------------------------------------------------------
    # Four customer accounts share same device DEV-555 and IP 103.111.45.2.
    # They buy high-value electronics from normal sellers and file return/refund claims.
    ring_ip = "103.111.45.2"
    ring_device = "DEV-555"
    ring_customers = ["C16", "C17", "C18", "C19"]
    
    for idx, cust_id in enumerate(ring_customers):
        order_id_counter += 1
        order_id = f"T{order_id_counter}"
        order_time = now - timedelta(days=3, hours=idx*6)
        
        # High value items from S06 (Hyderabad Tech)
        cursor.execute("""
            INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_id, cust_id, "S06", "D03", 22000.0, order_time.isoformat(), "Refunded", ring_ip, ring_device, f"Kondapur Apt {100+idx}, Hyderabad"))
        
        # Standard delivery events
        ship_time = order_time + timedelta(hours=6)
        cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (order_id, "scan", ship_time.isoformat(), 17.44, 78.38, "DEV-DP-D03"))
        
        deliv_time = ship_time + timedelta(days=1)
        cursor.execute("INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (order_id, "proof_of_delivery", deliv_time.isoformat(), 17.45, 78.39, "DEV-DP-D03"))

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    seed_data()
    print("Database seeded with simulation data.")
