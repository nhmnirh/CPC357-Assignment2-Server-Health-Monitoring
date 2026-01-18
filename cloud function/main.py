import base64
import json
import functions_framework
from google.cloud import bigquery
from datetime import datetime

# Initialize BigQuery Client once (Global scope)
bq_client = bigquery.Client()
dataset_id = 'server_metrics' # Match Step 1
table_id = 'telemetry_logs'   # Match Step 1

@functions_framework.cloud_event
def monitor_server_health(cloud_event):
    try:
        # 1. Decode Data
        pubsub_message = base64.b64decode(cloud_event.data["message"]["data"]).decode()
        metrics = json.loads(pubsub_message)
        
        # 2. Extract Data
        device = metrics.get("device_id", "Unknown")
        status = metrics.get("status", "OPTIMAL")
        cpu_usage = metrics.get("cpu_utilization_percent", 0)
        cpu_temp = metrics.get("cpu_temperature_c", 0)
        
        # 3. Log to Console (For Alerts)
        print(f"[{device}] Processing Data: CPU={cpu_usage}% | Status={status}")
        
        if status == "CRITICAL":
            print(f"🚨 CRITICAL ALERT: {device} is unstable! (CPU: {cpu_usage}%)")

        # 4. INSERT INTO BIGQUERY (The Storage Part)
        # We prepare the row strictly matching the Table Schema we created
        row_to_insert = [{
            "device_id": device,
            "cpu_utilization_percent": cpu_usage,
            "cpu_temperature_c": cpu_temp,
            "memory_used_percent": metrics.get("memory_used_percent", 0),
            "fan_speed_rpm": metrics.get("fan_speed_rpm", 0),
            "status": status,
            "timestamp": datetime.utcnow().isoformat()
        }]

        # Insert Command
        table_ref = f"{bq_client.project}.{dataset_id}.{table_id}"
        errors = bq_client.insert_rows_json(table_ref, row_to_insert)

        if errors:
            print(f"❌ BigQuery Error: {errors}")
        else:
            print(f"💾 Data saved to BigQuery.")

    except Exception as e:
        print(f"Error processing: {e}")