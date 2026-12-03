"""
Unit test verifying that the multi-variable analytics engine correctly
decouples sensor faults from true mechanical machine breakdown.
"""
import os
import sys

# Ensure root directory is on python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.database import init_db, log_telemetry, get_recent_telemetry
from backend.analytics_engine import MultiVariableSensorAnalytics
from simulator.telemetry_simulator import IndustrialTelemetrySimulator

def test_pipeline():
    init_db()
    analytics = MultiVariableSensorAnalytics()
    sim = IndustrialTelemetrySimulator()
    
    print("[1] Feeding 20 normal samples to prime rolling buffer...")
    for _ in range(20):
        s = sim.generate_sample()
        res = analytics.process_telemetry(s)
    assert res["fault_type"] == "NORMAL", f"Expected NORMAL, got {res['fault_type']}"
    print(" -> Normal condition verified successfully.")

    print("[2] Injecting Sensor Spike...")
    sim.set_mode("SENSOR_SPIKE")
    s_spike = sim.generate_sample()
    res_spike = analytics.process_telemetry(s_spike)
    print(f" -> Result for Sensor Spike: {res_spike['fault_type']} (Confidence: {res_spike['confidence']:.2f})")
    assert res_spike["fault_type"] == "SENSOR_SPIKE", f"Expected SENSOR_SPIKE, got {res_spike['fault_type']}"

    print("[3] Injecting Machine Mechanical Breakdown...")
    sim.set_mode("MACHINE_BREAKDOWN")
    for _ in range(5):
        s_breakdown = sim.generate_sample()
        res_breakdown = analytics.process_telemetry(s_breakdown)
    print(f" -> Result for Machine Breakdown: {res_breakdown['fault_type']} (Confidence: {res_breakdown['confidence']:.2f})")
    assert res_breakdown["fault_type"] == "MACHINE_BREAKDOWN", f"Expected MACHINE_BREAKDOWN, got {res_breakdown['fault_type']}"

    print("\nALL PIPELINE TESTS PASSED SUCCESSFULLY! The analytics engine successfully decouples sensor faults from machine breakdown.")

if __name__ == "__main__":
    test_pipeline()
