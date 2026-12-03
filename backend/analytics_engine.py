"""
Multi-Variable Analytics and Sensor Fault Detection Engine.
Differentiates between Sensor Failures (Drift, Freeze, Spikes, Noise)
and Genuine Machine Mechanical Breakdowns using cross-correlation & Isolation Forest.
"""

import numpy as np
import pandas as pd
from collections import deque
from sklearn.ensemble import IsolationForest

class MultiVariableSensorAnalytics:
    def __init__(self, window_size=50):
        self.window_size = window_size
        self.history = deque(maxlen=window_size)
        
        # Isolation Forest for multivariate outlier scoring
        self.model = IsolationForest(
            n_estimators=100,
            contamination=0.08,
            random_state=42
        )
        self.is_fitted = False
        self._pretrain_baseline()

    def _pretrain_baseline(self):
        """Pre-trains Isolation Forest on simulated nominal operating conditions."""
        np.random.seed(42)
        n_samples = 300
        # Normal machine running at 1450 RPM
        vib_x = np.random.normal(0.12, 0.02, n_samples)
        vib_y = np.random.normal(0.14, 0.02, n_samples)
        vib_z = np.random.normal(0.98, 0.03, n_samples) # Gravity baseline
        temp = np.random.normal(42.0, 1.2, n_samples)
        pressure = np.random.normal(1013.25, 2.0, n_samples)
        
        vib_mag = np.sqrt(vib_x**2 + vib_y**2 + vib_z**2)
        X_train = np.column_stack([vib_mag, temp, pressure])
        self.model.fit(X_train)
        self.is_fitted = True

    def process_telemetry(self, record):
        """
        Ingests a new telemetry sample and returns diagnostic results:
        - anomaly_score
        - fault_type: [NORMAL, SENSOR_SPIKE, SENSOR_DRIFT, SENSOR_FREEZE, SENSOR_NOISE, MACHINE_BREAKDOWN]
        - confidence
        - explanation
        - recommendation
        """
        vib_mag = float(np.sqrt(record["vib_x"]**2 + record["vib_y"]**2 + record["vib_z"]**2))
        current_vector = np.array([[vib_mag, record["temp"], record["pressure"]]])
        
        # Add to rolling buffer
        self.history.append({
            "vib_x": record["vib_x"],
            "vib_y": record["vib_y"],
            "vib_z": record["vib_z"],
            "vib_mag": vib_mag,
            "temp": record["temp"],
            "pressure": record["pressure"]
        })
        
        # Compute ML Outlier Score: decision_function returns lower values for anomalies
        raw_score = self.model.decision_function(current_vector)[0]
        # Normalized score: 0.0 (perfectly normal) to 1.0 (severe deviation)
        anomaly_score = float(np.clip(0.5 - (raw_score * 3.5), 0.0, 1.0))
        
        # Default diagnostic classification
        fault_type = "NORMAL"
        confidence = 0.96
        explanation = "All sensor variables within normal operational limits."
        recommendation = "Continue standard monitoring."

        # If buffer is ready, execute multi-variable decoupling logic
        if len(self.history) >= 10:
            df = pd.DataFrame(self.history)
            
            # 1. SENSOR FREEZE CHECK: Variance drops to near zero across the time window
            var_vib = df["vib_mag"].tail(10).var()
            var_temp = df["temp"].tail(10).var()

            if var_vib < 1e-6 and len(df) >= 10:
                fault_type = "SENSOR_FREEZE"
                confidence = 0.98
                explanation = "Vibration sensor (MPU-6050) output is static/frozen. Transducer stall or bus lock."
                recommendation = "Inspect MPU-6050 I2C bus wiring and power rails. Recalibrate transducer."
            
            elif var_temp < 1e-6 and len(df) >= 10:
                fault_type = "SENSOR_FREEZE"
                confidence = 0.98
                explanation = "Temperature sensor (BMP280) output is static/frozen at a fixed value."
                recommendation = "Check BMP280 probe connection. Inspect ADC register locking."

            # 2. SENSOR CALIBRATION DRIFT CHECK: Continuous linear drift in temp without mechanical work change
            elif abs(df["temp"].iloc[-1] - df["temp"].iloc[0]) > 6.0 and df["vib_mag"].mean() < 1.3:
                fault_type = "SENSOR_DRIFT"
                confidence = 0.92
                explanation = "Monotonic drift detected on temperature probe uncoupled with vibration baseline."
                recommendation = "Perform 2-point temperature calibration on BMP280 probe."

            # 3. MULTI-VARIABLE DECOUPLING (Spike vs Noise vs Machine Mechanical Fault)
            elif anomaly_score > 0.50 or vib_mag > 2.0 or df["temp"].iloc[-1] > 55.0:
                # Calculate cross-correlation matrix across variables
                corr_matrix = df[["vib_mag", "temp", "pressure"]].corr().fillna(0)
                vib_temp_corr = abs(corr_matrix.loc["vib_mag", "temp"])
                
                # Check for single-sample impulse spike (isolated peak)
                recent_vibs = df["vib_mag"].values[-6:]
                is_isolated_spike = (recent_vibs[-1] > 2.0 * np.median(recent_vibs[:-1])) or (vib_mag > 2.5)

                # Coupled Machine Breakdown: Both vibration AND temperature escalate concurrently
                if df["vib_mag"].iloc[-1] > 1.4 and df["temp"].iloc[-1] > 55.0:
                    fault_type = "MACHINE_BREAKDOWN"
                    confidence = 0.97
                    explanation = "Coupled multi-variable surge: high vibration and elevated temperature detected simultaneously!"
                    recommendation = "CRITICAL: Urgent maintenance required. Inspect motor bearings, alignment, and lubrication."

                # Single sensor impulse spike: High vibration peak with zero thermal coupling
                elif is_isolated_spike and (df["temp"].iloc[-1] < 50.0):
                    fault_type = "SENSOR_SPIKE"
                    confidence = 0.95
                    explanation = "Transient acceleration shock spike (>2.5g) with zero thermodynamic coupling."
                    recommendation = "Inspect sensor mounting bracket; check for loose cable shield or EMI burst."

                # High variance electrical noise
                elif df["vib_mag"].tail(10).std() > 0.35 and vib_temp_corr < 0.25:
                    fault_type = "SENSOR_NOISE"
                    confidence = 0.89
                    explanation = "High-frequency electrical noise detected in transducer stream (SNR degraded)."
                    recommendation = "Inspect RC grounding filters and check for electromagnetic motor interference."

                else:
                    fault_type = "MACHINE_BREAKDOWN"
                    confidence = 0.85
                    explanation = "Multivariate telemetry pattern significantly diverges from baseline operation."
                    recommendation = "Schedule machine diagnostic inspection."

        return {
            "vib_mag": round(vib_mag, 3),
            "anomaly_score": round(anomaly_score, 3),
            "fault_type": fault_type,
            "confidence": round(confidence, 3),
            "explanation": explanation,
            "recommendation": recommendation
        }

    def get_correlation_matrix(self):
        """Returns current Pearson correlation matrix of buffered telemetry."""
        if len(self.history) < 5:
            return pd.DataFrame(np.eye(3), columns=["Vibration", "Temperature", "Pressure"], index=["Vibration", "Temperature", "Pressure"])
        df = pd.DataFrame(self.history)
        corr = df[["vib_mag", "temp", "pressure"]].corr().fillna(0)
        corr.columns = ["Vibration", "Temperature", "Pressure"]
        corr.index = ["Vibration", "Temperature", "Pressure"]
        return corr.round(3)
