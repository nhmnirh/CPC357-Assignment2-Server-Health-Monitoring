import time
import json
import psutil
import random
import os
import subprocess # Needed to run Pi commands
from google.cloud import pubsub_v1

# --- CONFIGURATION ---
PROJECT_ID = "vital-victor-481702-k7" 
TOPIC_ID = "server-health"
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "key.json"

publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)

def get_real_pi_temp():
    """Reads the actual hardware temperature from Raspberry Pi GPU"""
    try:
        # Run the standard Pi command to check temp
        result = subprocess.run(['vcgencmd', 'measure_temp'], capture_output=True, text=True)
        # Output looks like "temp=42.5'C". We clean it to get just 42.5
        temp_str = result.stdout.strip().replace('temp=', '').replace("'C", '')
        return float(temp_str)
    except Exception as e:
        print(f"Sensor Error: {e}")
        return 45.0 # Fallback if something goes wrong

print(f"--- Raspberry Pi Hardware Monitor Started ---")
print(f"Target: Google Cloud Pub/Sub [{TOPIC_ID}]")

while True:
    # ==============================
    # 1. REAL SENSORS (Hardware)
    # ==============================
    real_cpu_percent = psutil.cpu_percent(interval=1)
    real_ram = psutil.virtual_memory()
    real_temp = get_real_pi_temp() 
    
    # ==============================
    # 2. SIMULATED SENSORS (The "Virtual" Part)
    # ==============================
    # We still simulate these because the Pi doesn't have sensors for them built-in
    
    # Simulate Fan RPM based on REAL Temperature
    sim_fan_rpm = 2000 + int((real_temp - 30) * 80)
    
    # Simulate Voltage
    sim_voltage = 5.0 + random.uniform(-0.1, 0.1) # Pi runs on 5V, not 12V
    
    # Simulate Power (Watts)
    sim_power_watts = 3.0 + (real_cpu_percent * 0.1) # Pi uses ~3-5 Watts

    # ==============================
    # 3. BUILD THE PAYLOAD
    # ==============================
    payload = {
        "device_id": "RASPBERRY-PI-001", # Updated Name
        "timestamp": time.time(),
        
        # CPU Metrics
        "cpu_utilization_percent": real_cpu_percent,
        "cpu_temperature_c": real_temp, # Real Data!
        
        # Memory Metrics
        "memory_used_percent": real_ram.percent,
        "memory_total_gb": round(real_ram.total / (1024**3), 1),
        
        # Thermal & Cooling
        "fan_speed_rpm": sim_fan_rpm,
        "ambient_temp_c": 26.0, 
        
        # Power & Voltage
        "power_consumption_watts": round(sim_power_watts, 1),
        "voltage_rail_12v": round(sim_voltage, 2), # Sending 5V data to 12V field is fine for PoC
        
        # Status Logic
        "status": "CRITICAL" if real_cpu_percent > 85 else "OPTIMAL"
    }

    # ==============================
    # 4. SEND TO CLOUD
    # ==============================
    try:
        data_str = json.dumps(payload).encode("utf-8")
        future = publisher.publish(topic_path, data_str)
        msg_id = future.result()
        
        print(f"Sent Real Data | CPU: {real_cpu_percent}% | Temp: {real_temp}C (Real) | Fan: {sim_fan_rpm}RPM")
    except Exception as e:
        print(f"Error sending: {e}")
        
    time.sleep(3)
