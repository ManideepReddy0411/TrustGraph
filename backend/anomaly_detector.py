import sqlite3
import json
import os
from datetime import datetime, timedelta
import networkx as nx
from backend.database import get_db_connection

# Mock seller portal device/IP logins to build the graph
# In a real system, these would be fetched from merchant portal session logs.
SELLER_PORTAL_LOGINS = {
    "S01": {"device_id": "DEV-999", "ip": "103.45.67.11"},
    "S02": {"device_id": "DEV-888", "ip": "192.168.10.55"},
    "S03": {"device_id": "DEV-S03", "ip": "103.22.45.103"},
    "S04": {"device_id": "DEV-S04", "ip": "103.22.45.104"},
    "S05": {"device_id": "DEV-S05", "ip": "103.22.45.105"},
    "S06": {"device_id": "DEV-S06", "ip": "103.22.45.106"},
    "S07": {"device_id": "DEV-S07", "ip": "103.22.45.107"},
    "S08": {"device_id": "DEV-S08", "ip": "103.22.45.108"},
    "S09": {"device_id": "DEV-S09", "ip": "103.22.45.109"},
    "S10": {"device_id": "DEV-S10", "ip": "103.22.45.110"},
}

# Mock delivery partner device/IP logins
DP_PORTAL_LOGINS = {
    "D01": {"device_id": "DEV-888", "ip": "192.168.10.55"}, # Shared with S02!
    "D02": {"device_id": "DEV-D02", "ip": "103.22.45.202"},
    "D03": {"device_id": "DEV-D03", "ip": "103.22.45.203"},
    "D04": {"device_id": "DEV-D04", "ip": "103.22.45.204"},
    "D05": {"device_id": "DEV-D05", "ip": "103.22.45.205"},
}

def calculate_single_transaction_risk(order):
    """
    Computes a risk score [0.0, 1.0] based on transaction-level attributes.
    """
    risk = 0.1
    
    # 1. High value transaction (> 10,000 INR increases risk)
    if order["amount"] > 10000:
        risk += 0.2
        
    # 2. Status is Returned/Refunded (increases suspicion for that transaction)
    if order["status"] in ("Returned", "Refunded"):
        risk += 0.15
        
    # 3. Simple IP check (mocking AbuseIPDB/reputation score)
    # Let's say IPs starting with 103.111 (our Refund Ring) have reputation issues
    if order["customer_ip"].startswith("103.111"):
        risk += 0.35
        
    return min(risk, 1.0)

def build_network_graph(conn):
    """
    Constructs a heterogeneous NetworkX graph of actors and devices.
    """
    G = nx.Graph()
    cursor = conn.cursor()
    
    # Fetch actors
    cursor.execute("SELECT id, name FROM sellers")
    for r in cursor.fetchall():
        G.add_node(f"Seller:{r['id']}", type="Seller", name=r["name"])
        
    cursor.execute("SELECT id, name FROM delivery_partners")
    for r in cursor.fetchall():
        G.add_node(f"Courier:{r['id']}", type="Courier", name=r["name"])
        
    cursor.execute("SELECT id, name FROM customers")
    for r in cursor.fetchall():
        G.add_node(f"Customer:{r['id']}", type="Customer", name=r["name"])
        
    # Add logged devices & IPs for Sellers
    for seller_id, login in SELLER_PORTAL_LOGINS.items():
        dev_node = f"Device:{login['device_id']}"
        ip_node = f"IP:{login['ip']}"
        
        G.add_node(dev_node, type="Device")
        G.add_node(ip_node, type="IP")
        
        G.add_edge(f"Seller:{seller_id}", dev_node, relation="logged_on")
        G.add_edge(f"Seller:{seller_id}", ip_node, relation="logged_on")
        
    # Add logged devices & IPs for Delivery Partners
    for dp_id, login in DP_PORTAL_LOGINS.items():
        dev_node = f"Device:{login['device_id']}"
        ip_node = f"IP:{login['ip']}"
        
        G.add_node(dev_node, type="Device")
        G.add_node(ip_node, type="IP")
        
        G.add_edge(f"Courier:{dp_id}", dev_node, relation="logged_on")
        G.add_edge(f"Courier:{dp_id}", ip_node, relation="logged_on")

    # Fetch orders and add edges
    cursor.execute("SELECT * FROM orders")
    orders = cursor.fetchall()
    
    for o in orders:
        cust_node = f"Customer:{o['customer_id']}"
        sel_node = f"Seller:{o['seller_id']}"
        dp_node = f"Courier:{o['delivery_partner_id']}"
        dev_node = f"Device:{o['device_id']}"
        ip_node = f"IP:{o['customer_ip']}"
        addr_node = f"Address:{o['shipping_address']}"
        
        # Add hardware identifiers
        G.add_node(dev_node, type="Device")
        G.add_node(ip_node, type="IP")
        G.add_node(addr_node, type="Address")
        
        # Connect customer to their device, IP, and address
        G.add_edge(cust_node, dev_node, relation="used_device")
        G.add_edge(cust_node, ip_node, relation="used_ip")
        G.add_edge(cust_node, addr_node, relation="shipped_to")
        
        # Connect order flow
        G.add_edge(cust_node, sel_node, relation="ordered_from", amount=o["amount"], status=o["status"], order_id=o["id"])
        G.add_edge(dp_node, cust_node, relation="delivered_to", order_id=o["id"])
        G.add_edge(dp_node, sel_node, relation="picked_up_from", order_id=o["id"])
        
    return G

def detect_anomalies(conn, G):
    """
    Scans the graph for collusion loops, shared devices, and Sybil refund rings.
    """
    anomalies = []
    cursor = conn.cursor()
    
    # -------------------------------------------------------------
    # 1. Detect Self-Ordering Loops
    # -------------------------------------------------------------
    # Seller S and Customer C share the same Device or IP, AND Customer C orders from Seller S.
    cursor.execute("SELECT * FROM orders")
    orders = cursor.fetchall()
    
    for o in orders:
        c_node = f"Customer:{o['customer_id']}"
        s_node = f"Seller:{o['seller_id']}"
        
        # Find shared IPs or Devices between them
        shared_devices = set(G.neighbors(c_node)).intersection(set(G.neighbors(s_node)))
        shared_dev_ids = [d.split(":")[1] for d in shared_devices if d.startswith("Device:") or d.startswith("IP:")]
        
        if shared_dev_ids:
            # We found a loop!
            evidence_summary = (
                f"Self-Ordering Loop: Customer {o['customer_id']} and Seller {o['seller_id']} "
                f"share hardware/network credentials ({', '.join(shared_dev_ids)}) and transacted "
                f"order {o['id']} (Amount: {o['amount']} INR)."
            )
            
            evidence_trail = {
                "nodes": [c_node, s_node] + list(shared_devices),
                "connections": [
                    {"from": c_node, "to": s_node, "label": f"Ordered ({o['id']})"},
                    *[{"from": c_node, "to": n, "label": "Shared Credentials"} for n in shared_devices],
                    *[{"from": s_node, "to": n, "label": "Shared Credentials"} for n in shared_devices]
                ],
                "details": {
                    "order_id": o["id"],
                    "amount": o["amount"],
                    "shared_identifiers": shared_dev_ids
                }
            }
            
            anomalies.append({
                "case_id": f"CASE-SELF-{o['seller_id']}-{o['customer_id']}",
                "title": "Collusive Self-Ordering & Rating Inflation",
                "main_actor_id": o["seller_id"],
                "main_actor_type": "Seller",
                "risk_score": 0.98, # Extremely high certainty due to direct device matches
                "evidence_summary": evidence_summary,
                "evidence_trail": json.dumps(evidence_trail),
                "detection_type": "Graph Collusion"
            })

    # -------------------------------------------------------------
    # 2. Detect Delivery Partner & Seller Collusion (Pilferage / Refund)
    # -------------------------------------------------------------
    # Courier D and Seller S share Device/IP, and courier performs impossible deliveries.
    cursor.execute("""
        SELECT o.id as order_id, o.seller_id, o.delivery_partner_id, o.amount, o.status,
               s.name as seller_name, d.name as courier_name
        FROM orders o
        JOIN sellers s ON o.seller_id = s.id
        JOIN delivery_partners d ON o.delivery_partner_id = d.id
    """)
    active_orders = cursor.fetchall()
    
    for ao in active_orders:
        s_node = f"Seller:{ao['seller_id']}"
        d_node = f"Courier:{ao['delivery_partner_id']}"
        
        # Check if Seller and Courier share login credentials
        shared_devices = set(G.neighbors(s_node)).intersection(set(G.neighbors(d_node)))
        shared_dev_ids = [dev.split(":")[1] for dev in shared_devices if dev.startswith("Device:") or dev.startswith("IP:")]
        
        if shared_dev_ids:
            # Let's inspect delivery speed and GPS logs for this order
            cursor.execute("""
                SELECT * FROM delivery_events 
                WHERE order_id = ? 
                ORDER BY timestamp ASC
            """, (ao["order_id"],))
            events = cursor.fetchall()
            
            if len(events) >= 2:
                # Calculate time difference between consecutive events
                try:
                    t1 = datetime.fromisoformat(events[0]["timestamp"])
                    t2 = datetime.fromisoformat(events[1]["timestamp"])
                    time_diff_sec = (t2 - t1).total_seconds()
                except Exception:
                    time_diff_sec = 999999
                
                # Check if delivery happened in under 5 minutes (300 seconds) AND GPS coords match seller warehouse (same lat/long)
                is_impossible_delivery = (time_diff_sec < 300) and (events[0]["latitude"] == events[1]["latitude"])
                
                if is_impossible_delivery:
                    evidence_summary = (
                        f"Merchant-Courier Collusion: Seller {ao['seller_id']} ({ao['seller_name']}) "
                        f"and Courier {ao['delivery_partner_id']} ({ao['courier_name']}) share device/IP logs ({', '.join(shared_dev_ids)}). "
                        f"Order {ao['order_id']} was scanned picked up and delivered in {int(time_diff_sec)} seconds at the exact same location. "
                        f"Order status: {ao['status']}."
                    )
                    
                    evidence_trail = {
                        "nodes": [s_node, d_node] + list(shared_devices),
                        "connections": [
                            {"from": d_node, "to": s_node, "label": "Shared Credentials"},
                            *[{"from": s_node, "to": n, "label": "Logins"} for n in shared_devices],
                            *[{"from": d_node, "to": n, "label": "Logins"} for n in shared_devices]
                        ],
                        "details": {
                            "order_id": ao["order_id"],
                            "amount": ao["amount"],
                            "time_to_deliver_sec": time_diff_sec,
                            "seller_coordinates": f"{events[0]['latitude']}, {events[0]['longitude']}",
                            "delivery_coordinates": f"{events[1]['latitude']}, {events[1]['longitude']}"
                        }
                    }
                    
                    anomalies.append({
                        "case_id": f"CASE-COLL-{ao['seller_id']}-{ao['delivery_partner_id']}",
                        "title": "Merchant-Courier Shipment Pilferage Loop",
                        "main_actor_id": ao["seller_id"],
                        "main_actor_type": "Seller",
                        "risk_score": 0.99, # Extremely high risk of collusion
                        "evidence_summary": evidence_summary,
                        "evidence_trail": json.dumps(evidence_trail),
                        "detection_type": "Graph Collusion"
                    })

    # -------------------------------------------------------------
    # 3. Detect Refund Abuse Rings (Sybils)
    # -------------------------------------------------------------
    # Multiple customer nodes connected to the same device/IP who all request refunds.
    # Group customers by Device/IP and check return frequencies.
    for node in G.nodes():
        if G.nodes[node]["type"] in ("Device", "IP"):
            # Find all customer neighbors
            neighbors = [n for n in G.neighbors(node) if n.startswith("Customer:")]
            if len(neighbors) >= 3:
                # We have a hardware cluster. Let's check their return/refund counts
                cust_ids = [n.split(":")[1] for n in neighbors]
                placeholders = ",".join("?" for _ in cust_ids)
                
                cursor.execute(f"""
                    SELECT COUNT(*) as total_orders, 
                           SUM(CASE WHEN status IN ('Returned', 'Refunded') THEN 1 ELSE 0 END) as total_refunds
                    FROM orders
                    WHERE customer_id IN ({placeholders})
                """, cust_ids)
                stats = cursor.fetchone()
                
                if stats and stats["total_orders"] > 0:
                    refund_rate = stats["total_refunds"] / stats["total_orders"]
                    if refund_rate > 0.50 and stats["total_refunds"] >= 3:
                        # Refund ring detected!
                        cust_names = []
                        for cid in cust_ids:
                            cursor.execute("SELECT name FROM customers WHERE id = ?", (cid,))
                            res = cursor.fetchone()
                            if res:
                                cust_names.append(res["name"])
                                
                        evidence_summary = (
                            f"Refund Ring: {len(cust_ids)} customer accounts ({', '.join(cust_ids)}) "
                            f"sharing network entity {node.split(':')[1]} have placed {stats['total_orders']} orders "
                            f"with a {refund_rate*100:.1f}% refund rate (totaling {stats['total_refunds']} refunds)."
                        )
                        
                        evidence_trail = {
                            "nodes": [node] + neighbors,
                            "connections": [{"from": n, "to": node, "label": "Shared hardware/IP"} for n in neighbors],
                            "details": {
                                "linked_customers": cust_ids,
                                "names": cust_names,
                                "total_orders": stats["total_orders"],
                                "refunds": stats["total_refunds"],
                                "refund_rate": refund_rate
                            }
                        }
                        
                        # Generate a case for each customer in the ring
                        for cid in cust_ids:
                            anomalies.append({
                                "case_id": f"CASE-RING-{cid}",
                                "title": "Sybil Network Refund Abuse Ring",
                                "main_actor_id": cid,
                                "main_actor_type": "Customer",
                                "risk_score": 0.96,
                                "evidence_summary": evidence_summary,
                                "evidence_trail": json.dumps(evidence_trail),
                                "detection_type": "Graph Collusion"
                            })
                            
    return anomalies

def run_risk_assessment():
    """
    Main evaluation pipeline:
    - Builds the graph.
    - Scans for single-transaction ML rules.
    - Scans for graph collusion anomalies.
    - Calibrates and merges the risk score.
    - Creates Cases in the database.
    - Triggers Automated Actions according to the Guardrails.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Build the Network Graph
    G = build_network_graph(conn)
    
    # 2. Scan Graph Collusion Anomaly Engine
    graph_anomalies = detect_anomalies(conn, G)
    
    # Track which cases we've created to avoid duplicates
    created_case_ids = set()
    
    now_str = datetime.now().isoformat()
    
    for anomaly in graph_anomalies:
        case_id = anomaly["case_id"]
        if case_id in created_case_ids:
            continue
        created_case_ids.add(case_id)
        
        # Calculate single-transaction risk baseline
        # (Average transaction risk for that actor)
        if anomaly["main_actor_type"] == "Seller":
            cursor.execute("SELECT * FROM orders WHERE seller_id = ?", (anomaly["main_actor_id"],))
        elif anomaly["main_actor_type"] == "Courier":
            cursor.execute("SELECT * FROM orders WHERE delivery_partner_id = ?", (anomaly["main_actor_id"],))
        else:
            cursor.execute("SELECT * FROM orders WHERE customer_id = ?", (anomaly["main_actor_id"],))
        
        actor_orders = cursor.fetchall()
        if actor_orders:
            avg_ml_risk = sum(calculate_single_transaction_risk(o) for o in actor_orders) / len(actor_orders)
        else:
            avg_ml_risk = 0.1
            
        # Calibration of combined risk
        # Graph anomaly flag adds huge weight to create hybrid score
        graph_risk = anomaly["risk_score"]
        hybrid_risk = round(0.3 * avg_ml_risk + 0.7 * graph_risk, 3)
        
        # Determine Remediation status based on Guardrails
        # - Accuracy Threshold Guardrail: Automated hard actions require >=95% precision (score >= 0.95)
        # - Below 0.95, route to Human Investigator (status: 'Investigation') and apply soft holds
        status = "Investigation"
        action = "None"
        
        if hybrid_risk >= 0.95:
            # We apply an automatic remediation.
            # Sellers and Couriers are suspended, Customers are flagged.
            if anomaly["main_actor_type"] == "Seller":
                status = "Suspended"
                action = "Suspended"
                cursor.execute("UPDATE sellers SET status = 'Suspended' WHERE id = ?", (anomaly["main_actor_id"],))
            elif anomaly["main_actor_type"] == "Courier":
                status = "Suspended"
                action = "Suspended"
                cursor.execute("UPDATE delivery_partners SET status = 'Suspended' WHERE id = ?", (anomaly["main_actor_id"],))
            else:
                status = "Suspended"
                action = "Flagged"
                cursor.execute("UPDATE customers SET status = 'Flagged' WHERE id = ?", (anomaly["main_actor_id"],))
        elif hybrid_risk >= 0.75:
            # Apply soft hold (payout freeze, SLA verification)
            status = "Soft Hold"
            action = "Payout Hold"
            if anomaly["main_actor_type"] == "Seller":
                cursor.execute("UPDATE sellers SET status = 'Payout Hold' WHERE id = ?", (anomaly["main_actor_id"],))
            elif anomaly["main_actor_type"] == "Courier":
                cursor.execute("UPDATE delivery_partners SET status = 'Payout Hold' WHERE id = ?", (anomaly["main_actor_id"],))
        
        # Save Case record
        cursor.execute("""
            INSERT OR REPLACE INTO cases (id, title, main_actor_id, main_actor_type, status, detection_type, risk_score, evidence_summary, evidence_trail, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            case_id,
            anomaly["title"],
            anomaly["main_actor_id"],
            anomaly["main_actor_type"],
            status,
            "Hybrid",
            hybrid_risk,
            anomaly["evidence_summary"],
            anomaly["evidence_trail"],
            now_str
        ))
        
        # Audit Trail (immutable logs)
        cursor.execute("""
            INSERT INTO delivery_events (order_id, event_type, timestamp, latitude, longitude, device_id)
            VALUES (?, 'scan', ?, 0, 0, ?)
        """, (f"SYSTEM-AUDIT-{case_id}", now_str, f"Action: {action} applied automatically. Reason: {anomaly['title']}"))
        
    conn.commit()
    conn.close()

if __name__ == "__main__":
    run_risk_assessment()
    print("Risk assessment completed. Case table generated based on graph collusion detection.")
