"""
Telemetry Simulator and Controlled Fault Injector.
Simulates realistic industrial machine operation and provides interactive
injection for 5 operational states:
1. Normal Machine Run
2. Sensor Spike (MPU-6050 impulse)
3. Sensor Drift (BMP280 calibration drift)
4. Sensor Freeze (Dead sensor output)
5. True Machine Mechanical Breakdown (Coupled thermal + vibration surge)
"""

import time
import random
import numpy as np
from datetime import datetime

class IndustrialTelemetrySimulator:
    def __init__(self, device_id="Machine_01"):
        self.device_id = device_id
        self.mode = "NORMAL"
        self.drift_offset = 0.0
        self.frozen_val = None
        self.step_counter = 0

    def set_mode(self, mode):
        """Modes: NORMAL, SENSOR_SPIKE, SENSOR_DRIFT, SENSOR_FREEZE, SENSOR_NOISE, MACHINE_BREAKDOWN"""
        self.mode = mode
        if mode == "NORMAL":
            self.drift_offset = 0.0
            self.frozen_val = None
        print(f"Simulator switched to mode: {self.mode}")

    def generate_sample(self):
        self.step_counter += 1
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Nominal operational parameters (Electric Motor @ 1450 RPM)
        base_vib_x = 0.12 + np.random.normal(0, 0.015)
        base_vib_y = 0.14 + np.random.normal(0, 0.015)
        base_vib_z = 0.98 + np.random.normal(0, 0.02) # Gravitational Z baseline
        base_temp = 42.0 + np.random.normal(0, 0.5)
        base_pressure = 1013.25 + np.random.normal(0, 1.2)

        if self.mode == "NORMAL":
            return {
                "timestamp": now,
                "device_id": self.device_id,
                "vib_x": round(base_vib_x, 3),
                "vib_y": round(base_vib_y, 3),
                "vib_z": round(base_vib_z, 3),
                "temp": round(base_temp, 2),
                "pressure": round(base_pressure, 2)
            }

        elif self.mode == "SENSOR_SPIKE":
            # Transient spike only on accelerometer, zero change in temperature or pressure
            spike_val = base_vib_x + random.choice([2.8, -3.2, 3.5])
            # Auto-revert back to normal after one spike sample
            self.mode = "NORMAL"
            return {
                "timestamp": now,
                "device_id": self.device_id,
                "vib_x": round(spike_val, 3),
                "vib_y": round(base_vib_y, 3),
                "vib_z": round(base_vib_z, 3),
                "temp": round(base_temp, 2),
                "pressure": round(base_pressure, 2)
            }

        elif self.mode == "SENSOR_DRIFT":
            # Monotonic temperature drift upwards without vibration change
            self.drift_offset += 0.45
            drifted_temp = base_temp + self.drift_offset
            return {
                "timestamp": now,
                "device_id": self.device_id,
                "vib_x": round(base_vib_x, 3),
                "vib_y": round(base_vib_y, 3),
                "vib_z": round(base_vib_z, 3),
                "temp": round(drifted_temp, 2),
                "pressure": round(base_pressure, 2)
            }

        elif self.mode == "SENSOR_FREEZE":
            # Transducer outputs an identical frozen value with zero variance
            if self.frozen_val is None:
                self.frozen_val = (base_vib_x, base_vib_y, base_vib_z)
            return {
                "timestamp": now,
                "device_id": self.device_id,
                "vib_x": self.frozen_val[0],
                "vib_y": self.frozen_val[1],
                "vib_z": self.frozen_val[2],
                "temp": round(base_temp, 2),
                "pressure": round(base_pressure, 2)
            }

        elif self.mode == "SENSOR_NOISE":
            # High amplitude white noise on all accelerometer axes
            noise_x = base_vib_x + np.random.normal(0, 0.4)
            noise_y = base_vib_y + np.random.normal(0, 0.4)
            noise_z = base_vib_z + np.random.normal(0, 0.4)
            return {
                "timestamp": now,
                "device_id": self.device_id,
                "vib_x": round(noise_x, 3),
                "vib_y": round(noise_y, 3),
                "vib_z": round(noise_z, 3),
                "temp": round(base_temp, 2),
                "pressure": round(base_pressure, 2)
            }

        elif self.mode == "MACHINE_BREAKDOWN":
            # Genuine mechanical bearing seizure / misalignment:
            # BOTH vibration and temperature escalate drastically in a physically coupled manner!
            breakdown_vib_x = base_vib_x + 0.85 + np.random.normal(0, 0.1)
            breakdown_vib_y = base_vib_y + 0.90 + np.random.normal(0, 0.1)
            breakdown_vib_z = base_vib_z + 0.70 + np.random.normal(0, 0.1)
            breakdown_temp = base_temp + 22.0 + np.random.normal(0, 1.0) # > 60°C
            breakdown_press = base_pressure - 15.0 + np.random.normal(0, 1.5)
            return {
                "timestamp": now,
                "device_id": self.device_id,
                "vib_x": round(breakdown_vib_x, 3),
                "vib_y": round(breakdown_vib_y, 3),
                "vib_z": round(breakdown_vib_z, 3),
                "temp": round(breakdown_temp, 2),
                "pressure": round(breakdown_press, 2)
            }

        return {}
