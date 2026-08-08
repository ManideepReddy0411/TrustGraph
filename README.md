# Trust Graph | Multi-Actor Fraud Detection & Remediation

This project is a full-stack MVP built for **Track 5: Trust Graph (Multi-Actor Fraud Detection & Remediation)** in the AI Build 2026 Student Hackathon.

It demonstrates a graph-based anomaly detection engine combined with transactional ML risk rules, graduated remediation flows, livelihood safeguards, and real-time cohort fairness auditing.

---

## Technical Stack & Architecture

- **Backend**: Python 3.14, FastAPI, NetworkX (Graph structure and cycle logic), SQLite (Persistent storage).
- **Frontend**: HTML5, Vanilla CSS (Premium Dark Theme, Glassmorphism, Responsive Grid), Vis.js (Interactive Graph canvas mapping collusion loops), Chart.js (Cohort action rates/fairness metrics).
- **Automation Guardrails**:
  1. **Accuracy Threshold**: Automatic hard suspensions are only applied when the hybrid risk score is $\ge 0.95$. Otherwise, cases are routed to a human investigator and placed on soft holds.
  2. **Livelihood Guardrail**: Automated actions trigger a time-bound review SLA (48h count-down visible to affected partners). They can file appeals directly from their portal, which are instantly routed back to the investigator desk.
  3. **Auditability**: Every case translates binary graph signals and logs into clean, human-readable natural language evidence summaries.
  4. **Fairness Dashboard**: Real-time auditing of action rates across seller size, tenure, and courier cohorts to prevent biased detection behaviors.

---

## Getting Started

### Prerequisites
- Python Launcher `py` (or Python 3.10+) installed.

### Setup and Launch
1. Double-click the **`run.bat`** file in the root directory.
   - This automatically initializes the SQLite schema (`backend/trust_graph.db`).
   - Seeds the database with synthetic normal transactions and injected fraud scenarios.
   - Triggers the NetworkX anomaly evaluation to populate flagged cases.
   - Launches the FastAPI dev server on `http://localhost:8000`.

2. Open your web browser and navigate to:
   [**`http://localhost:8000`**](http://localhost:8000)

---

## Fraud Scenarios Injected

1. **Self-Ordering Loop (Delhi Electro `S01`)**:
   - Merchant creates a client account (`C15`) on the same physical hardware (`DEV-999`) and IP (`103.45.67.11`).
   - Places cheap orders and immediately leaves 5-star feedback to inflate ratings.
   - Detected by NetworkX via path cycles: `Seller -> Device -> Customer -> Order -> Seller`.

2. **Merchant-Courier Pilferage (Mumbai Fashions `S02` & Ramesh Express `D01`)**:
   - Seller and courier log in via the same device ID (`DEV-888`).
   - Courier scans packages as "picked up" and "delivered" in less than 3 minutes at the merchant's warehouse coordinates.
   - Customer (`C08`) claims a refund for an empty box.
   - Detected via impossible delivery speeds coupled with shared login footprints.

3. **Sybil Refund Ring (`C16` - `C19`)**:
   - Four distinct customer accounts login via different profiles but share the same IP/Device footprint.
   - Order high-value items and request refunds on all of them, claiming defects.
   - Single-transaction classifiers see isolated incidents, but the graph links them into a single refund ring.

---

## Directory Structure

```
d:\Trust Graph\
│
├── run.bat                 # Quick-launch batch file
├── README.md               # Documentation
│
├── backend\                # Python FastAPI API & Models
│   ├── database.py         # SQLite connection & table creation
│   ├── simulation.py       # Seeds transaction history and collusion rings
│   ├── anomaly_detector.py # NetworkX Graph Engine & risk scoring
│   ├── main.py             # Server endpoints & static file hosting
│   └── requirements.txt    # Pip dependency list
│
└── static\                 # Frontend Dashboard Interface
    ├── index.html          # HTML structure
    ├── style.css           # Premium styling sheet
    └── app.js              # State logic, Chart.js & Vis.js integrations
```
