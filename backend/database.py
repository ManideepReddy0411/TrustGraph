import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(__file__), "trust_graph.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Sellers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sellers (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        tenure_months INTEGER NOT NULL,
        size_tier TEXT NOT NULL,
        rating REAL NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Active', 'Payout Hold', 'Suspended'))
    )
    """)
    
    # 2. Delivery Partners Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS delivery_partners (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        tenure_months INTEGER NOT NULL,
        cohort TEXT NOT NULL CHECK(cohort IN ('New', 'Experienced')),
        status TEXT NOT NULL CHECK(status IN ('Active', 'Payout Hold', 'Suspended'))
    )
    """)
    
    # 3. Customers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Active', 'Flagged'))
    )
    """)
    
    # 4. Orders Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id TEXT PRIMARY KEY,
        customer_id TEXT NOT NULL,
        seller_id TEXT NOT NULL,
        delivery_partner_id TEXT NOT NULL,
        amount REAL NOT NULL,
        timestamp TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Pending', 'Shipped', 'Delivered', 'Returned', 'Refunded')),
        customer_ip TEXT NOT NULL,
        device_id TEXT NOT NULL,
        shipping_address TEXT NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (seller_id) REFERENCES sellers(id),
        FOREIGN KEY (delivery_partner_id) REFERENCES delivery_partners(id)
    )
    """)
    
    # 5. Delivery Events (Scans, GPS pings)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS delivery_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT NOT NULL,
        event_type TEXT NOT NULL CHECK(event_type IN ('scan', 'GPS_ping', 'proof_of_delivery')),
        timestamp TEXT NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        device_id TEXT NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id)
    )
    """)
    
    # 6. Cases Table (Investigations)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cases (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        main_actor_id TEXT NOT NULL,
        main_actor_type TEXT NOT NULL CHECK(main_actor_type IN ('Seller', 'Delivery Partner', 'Customer')),
        status TEXT NOT NULL CHECK(status IN ('Flagged', 'Investigation', 'Soft Hold', 'Suspended', 'Cleared')),
        detection_type TEXT NOT NULL CHECK(detection_type IN ('Single-Transaction', 'Graph Collusion', 'Hybrid')),
        risk_score REAL NOT NULL,
        evidence_summary TEXT NOT NULL,
        evidence_trail TEXT NOT NULL, -- JSON string
        created_at TEXT NOT NULL
    )
    """)
    
    # 7. Appeals Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS appeals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id TEXT NOT NULL,
        actor_type TEXT NOT NULL CHECK(actor_type IN ('Seller', 'Delivery Partner')),
        actor_id TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Pending', 'Approved', 'Rejected')),
        justification TEXT NOT NULL,
        created_at TEXT NOT NULL,
        reviewed_at TEXT,
        FOREIGN KEY (case_id) REFERENCES cases(id)
    )
    """)
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at:", DB_PATH)
