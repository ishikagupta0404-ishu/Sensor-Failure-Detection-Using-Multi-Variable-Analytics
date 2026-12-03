"""
Database persistence module for Industrial Sensor Failure Detection System.
Stores real-time telemetry, calculated health metrics, and event audit trails.
"""

import sqlite3
import os
from datetime import datetime

DB_FILE = os.path.join(os.path.dirname(__file__), "industrial_telemetry.db")

def get_connection():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Telemetry Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        device_id TEXT NOT NULL,
        vib_x REAL NOT NULL,
        vib_y REAL NOT NULL,
        vib_z REAL NOT NULL,
        vib_mag REAL NOT NULL,
        temp REAL NOT NULL,
        pressure REAL NOT NULL,
        anomaly_score REAL,
        fault_type TEXT NOT NULL,
        confidence REAL
    )
    """)
    
    # Alerts Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        fault_type TEXT NOT NULL,
        severity TEXT NOT NULL,
        description TEXT NOT NULL,
        acknowledged INTEGER DEFAULT 0
    )
    """)
    conn.commit()
    conn.close()

def log_telemetry(record):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO telemetry (timestamp, device_id, vib_x, vib_y, vib_z, vib_mag, temp, pressure, anomaly_score, fault_type, confidence)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        record.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        record.get("device_id", "Machine_01"),
        record["vib_x"],
        record["vib_y"],
        record["vib_z"],
        record.get("vib_mag", (record["vib_x"]**2 + record["vib_y"]**2 + record["vib_z"]**2)**0.5),
        record["temp"],
        record["pressure"],
        record.get("anomaly_score", 0.0),
        record.get("fault_type", "NORMAL"),
        record.get("confidence", 0.95)
    ))
    conn.commit()
    conn.close()

def log_alert(fault_type, severity, description):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO alerts (timestamp, fault_type, severity, description, acknowledged)
    VALUES (?, ?, ?, ?, 0)
    """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), fault_type, severity, description))
    conn.commit()
    conn.close()

def get_recent_telemetry(limit=100):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM telemetry ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows[::-1]

def get_recent_alerts(limit=20):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at:", DB_FILE)
