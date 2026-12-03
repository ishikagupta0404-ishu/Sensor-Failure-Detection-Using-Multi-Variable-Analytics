# Industrial Sensor Failure Detection Using Multi-Variable Analytics
### HCLTech Career Shaper Programme | Project No. 03 (Embedded Systems & IoT)
**Learner:** Ishika Gupta (Roll: 2300320210025)  
**Mentors:** Raveendra Reddy Medam & Neredimalli Jagadeep  
**Institution:** ABES Engineering College Ghaziabad  

---

## 📌 Project Overview
Industrial machinery relies heavily on multi-variable sensor networks (vibration, temperature, and pressure). However, traditional single-variable threshold monitors cannot differentiate between a **failing sensor** (sensor drift, signal freeze, electrical spike, or noise) and a **true machine mechanical failure**.

This project provides an end-to-end IoT solution that:
1. Samples multi-channel physical parameters via an **ESP32 Edge Node** (MPU-6050 + BMP280).
2. Transmits timestamped telemetry via **MQTT / HiveMQ**.
3. Ingests telemetry in Python to calculate rolling **cross-correlation matrices** and run an **Isolation Forest ML model**.
4. Decouples sensor faults from real machinery breakdown:
   - **Isolated Spike / Drift / Freeze:** Flagged as a sensor hardware fault. Prevents costly, unnecessary plant shutdowns!
   - **Coupled Surge (Vibration + Temp):** Classified as an authentic mechanical breakdown requiring immediate maintenance.
5. Provides an interactive **Streamlit Dashboard** with real-time strip charts, health indicators, and fault injection testing controls.

---

## 📂 Project Structure
```
industrial_sensor_failure_detection/
├── firmware/
│   └── esp32_sensor_node.ino         # ESP32 C++ firmware for MPU-6050 & BMP280 with MQTT
├── backend/
│   ├── database.py                   # SQLite schema, telemetry logger & alert database
│   └── analytics_engine.py           # Isolation Forest + cross-correlation fault decoupling
├── simulator/
│   └── telemetry_simulator.py        # Real-time hardware & fault injection simulator
├── dashboard/
│   └── app.py                        # Streamlit web dashboard with interactive controls
├── requirements.txt                  # Python dependencies
└── README.md                         # Setup & execution instructions
```

---

## 🚀 Quick Start Guide

### Step 1: Install Python Dependencies
Ensure Python 3.9+ is installed, then run:
```bash
pip install -r requirements.txt
```

### Step 2: Initialize Database and Run Unit Test
Test the database and analytics engine:
```bash
python backend/database.py
```

### Step 3: Launch the Streamlit Monitoring Dashboard
Run the dashboard application:
```bash
streamlit run dashboard/app.py
```
Open your browser at `http://localhost:8501`.

### Step 4: Test Fault Injection in Dashboard
Use the sidebar buttons to inject real-world faults:
- **Normal:** Standard 1450 RPM motor operation.
- **Spike:** Single-axis transient shock spike (MPU-6050) without thermal change.
- **Drift:** Calibration temperature creep (BMP280) uncoupled with vibration.
- **Freeze:** Dead sensor outputting a static value across time.
- **Noise:** Electrical noise burst (loose wire / poor grounding).
- **Machine Fault:** Simultaneous severe surge in vibration and temperature.

---

## 🔌 Hardware Wiring & Pinout (ESP32 DevKit v1)
| Component Pin | ESP32 GPIO | Description |
| :--- | :--- | :--- |
| **MPU-6050 VCC / BMP280 VCC** | 3.3V | Regulated power rail |
| **MPU-6050 GND / BMP280 GND** | GND | Common ground |
| **MPU-6050 SDA / BMP280 SDA** | GPIO 21 | I2C Data bus |
| **MPU-6050 SCL / BMP280 SCL** | GPIO 22 | I2C Clock bus |
# Sensor-Failure-Detection-Using-Multi-Variable-Analytics
