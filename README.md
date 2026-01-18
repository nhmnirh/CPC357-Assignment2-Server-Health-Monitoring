# Server Health Monitoring System - IoT Application on GCP

A comprehensive **IoT-based server health monitoring system** built on Google Cloud Platform. This system collects real-time telemetry data from a Raspberry Pi edge device, processes it through cloud functions, stores it in BigQuery, and visualizes it through an interactive Streamlit dashboard.

## 🎯 Project Overview

This application demonstrates a complete end-to-end IoT solution that:

- **Collects** real-time server metrics (CPU, temperature, memory, disk usage) from edge devices
- **Transmits** data securely to Google Cloud Pub/Sub
- **Processes** metrics in Cloud Functions with alert logic
- **Stores** historical data in BigQuery data warehouse
- **Visualizes** metrics in a professional Streamlit dashboard with real-time updates

## 🚀 Quick Start

### Prerequisites

- **Raspberry Pi 4+** with Python 3.8+
- **Google Cloud Account** with:
  - GCP Project with billing enabled
  - BigQuery API enabled
  - Cloud Pub/Sub API enabled
  - Cloud Functions API enabled
- **Python 3.8+** for dashboard

### 1. Setup Google Cloud Project

```bash
# Create GCP project
gcloud projects create server-health-monitoring --set-as-default

# Enable required APIs
gcloud services enable bigquery.googleapis.com
gcloud services enable pubsub.googleapis.com
gcloud services enable cloudfunctions.googleapis.com

# Create service account
gcloud iam service-accounts create iot-processor
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member=serviceAccount:iot-processor@PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/bigquery.dataEditor

# Create and download key.json
gcloud iam service-accounts keys create key.json \
  --iam-account=iot-processor@PROJECT_ID.iam.gserviceaccount.com
```

### 2. Create BigQuery Dataset and Tables

```sql
-- Create dataset
CREATE SCHEMA server_metrics;

-- Create telemetry logs table
CREATE TABLE server_metrics.telemetry_logs (
  timestamp TIMESTAMP,
  device_id STRING,
  cpu_utilization_percent FLOAT64,
  cpu_temperature_c FLOAT64,
  memory_usage_percent FLOAT64,
  disk_usage_percent FLOAT64,
  network_bandwidth_mbps FLOAT64,
  status STRING,
  alert_flag BOOL
);
```

### 3. Setup Pub/Sub Topic

```bash
# Create topic
gcloud pubsub topics create server-health

# Create subscription for Cloud Function
gcloud pubsub subscriptions create server-health-sub \
  --topic=server-health \
  --push-endpoint=https://REGION-PROJECT_ID.cloudfunctions.net/monitor_server_health \
  --push-auth-service-account=iot-processor@PROJECT_ID.iam.gserviceaccount.com
```

### 4. Deploy Cloud Function

```bash
cd cloud_function/

gcloud functions deploy monitor_server_health \
  --runtime python312 \
  --trigger-topic server-health \
  --entry-point monitor_server_health \
  --set-env-vars GCP_PROJECT_ID=PROJECT_ID \
  --service-account=iot-processor@PROJECT_ID.iam.gserviceaccount.com
```

### 5. Setup Raspberry Pi

```bash
# SSH into Raspberry Pi
ssh pi@raspberrypi.local

# Clone/download project files
git clone <repository-url> ~/iot-monitor
cd ~/iot-monitor/raspberry_pi

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Add key.json to the directory
# Start monitoring agent
python server.py
```

### 6. Run Streamlit Dashboard

```bash
cd streamlit_dashboard/

# Create virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run dashboard
streamlit run dashboard.py
```

## 📖 References

- [Google Cloud Pub/Sub Docs](https://cloud.google.com/pubsub/docs)
- [BigQuery Documentation](https://cloud.google.com/bigquery/docs)
- [Cloud Functions Guide](https://cloud.google.com/functions/docs)
- [Streamlit Documentation](https://docs.streamlit.io)
- [Raspberry Pi Documentation](https://www.raspberrypi.com/documentation/)

## 👤 Author

CPC357 - Assignment 2  
Server Health Monitoring System  
Date: January 2026

## 📄 License

This project is provided as-is for educational purposes.

---

**Last Updated:** January 18, 2026  
**Version:** 1.0.0
