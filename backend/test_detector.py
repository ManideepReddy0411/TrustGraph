import sqlite3
import os
import sys

# Ensure backend folder is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import init_db, get_db_connection, DB_PATH
from backend.simulation import seed_data
from backend.anomaly_detector import run_risk_assessment

def run_tests():
    print("==========================================================")
    print("             TRUST GRAPH VERIFICATION SUITE")
    print("==========================================================")
    
    # 1. Initialize and verify DB file
    print("\n[Test 1] Database Initialization...")
    init_db()
    if os.path.exists(DB_PATH):
        print("  --> SUCCESS: DB file created at", DB_PATH)
    else:
        print("  --> FAILED: DB file not found.")
        return False

    # 2. Seed simulation data
    print("\n[Test 2] Seeding Simulation Data...")
    try:
        seed_data()
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM sellers")
        sellers_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM orders")
        orders_count = cursor.fetchone()[0]
        
        print(f"  --> SUCCESS: Seeded {sellers_count} sellers and {orders_count} orders.")
        conn.close()
    except Exception as e:
        print("  --> FAILED: Error seeding simulation data:", str(e))
        return False

    # 3. Run Graph Anomaly Detection
    print("\n[Test 3] Running Graph Anomaly Detection Engine...")
    try:
        run_risk_assessment()
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM cases")
        cases_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT id, title, risk_score, status FROM cases")
        cases = cursor.fetchall()
        
        print(f"  --> SUCCESS: Anomaly engine flagged {cases_count} cases.")
        print("\nFlagged Cases Audit Trail:")
        for idx, case in enumerate(cases):
            print(f"    Case #{idx+1}: {case['id']} | {case['title']} | Risk: {case['risk_score']*100}% | Action: {case['status']}")
            
        # Assertions
        case_ids = [c['id'] for c in cases]
        assert any("CASE-SELF-S01" in cid for cid in case_ids), "Missing Delhi Electro Self-Ordering loop case"
        assert any("CASE-COLL-S02-D01" in cid for cid in case_ids), "Missing Ramesh Express & Mumbai Fashions merchant-courier collusion case"
        assert any("CASE-RING-C16" in cid for cid in case_ids), "Missing Sybil Refund Ring cases"
        
        print("\n  --> SUCCESS: All targeted collusion rings correctly flagged.")
        conn.close()
    except Exception as e:
        print("  --> FAILED: Anomaly detection assertion failed:", str(e))
        import traceback
        traceback.print_exc()
        return False

    print("\n==========================================================")
    print("             VERIFICATION SUITE: PASSED")
    print("==========================================================")
    return True

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
