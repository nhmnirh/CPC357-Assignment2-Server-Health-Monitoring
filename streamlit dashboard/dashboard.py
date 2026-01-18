import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from google.cloud import bigquery
from datetime import datetime, timedelta
import time
import os

# Page Configuration
st.set_page_config(
    page_title="Server Health Monitor",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Professional Look with Light Theme
st.markdown("""
    <style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    /* Main Background - Light Gray */
    .main {
        background-color: #f8f9fa;
        font-family: 'Inter', sans-serif;
    }
    
    /* Metric Cards */
    div[data-testid="stMetricValue"] {
        font-size: 32px;
        font-weight: 700;
        color: #1a1a1a;
    }
    
    div[data-testid="stMetricLabel"] {
        font-size: 14px;
        font-weight: 600;
        color: #6c757d;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    div[data-testid="stMetricDelta"] {
        font-size: 14px;
        font-weight: 600;
    }
    
    /* Headers */
    h1 {
        color: #1a1a1a;
        font-weight: 800;
        padding-bottom: 15px;
        border-bottom: 4px solid #3b82f6;
        margin-bottom: 25px;
    }
    
    h2 {
        color: #2c3e50;
        font-weight: 700;
        margin-top: 30px;
        margin-bottom: 20px;
    }
    
    h3 {
        color: #34495e;
        font-weight: 600;
    }
    
    /* Status Badges */
    .status-optimal {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        padding: 10px 20px;
        border-radius: 25px;
        font-weight: 700;
        display: inline-block;
        box-shadow: 0 4px 6px rgba(16, 185, 129, 0.3);
        font-size: 16px;
    }
    
    .status-critical {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        color: white;
        padding: 10px 20px;
        border-radius: 25px;
        font-weight: 700;
        display: inline-block;
        animation: pulse 2s infinite;
        box-shadow: 0 4px 6px rgba(239, 68, 68, 0.4);
        font-size: 16px;
    }
    
    @keyframes pulse {
        0%, 100% { 
            opacity: 1;
            transform: scale(1);
        }
        50% { 
            opacity: 0.85;
            transform: scale(1.02);
        }
    }
    
    /* Sidebar - Professional Blue Gray */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f0f4f8 0%, #e2e8f0 100%);
        border-right: 2px solid #cbd5e0;
    }
    
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #2d3748;
    }
    
    section[data-testid="stSidebar"] label {
        color: #4a5568;
        font-weight: 600;
    }
    
    /* Cards */
    .metric-card {
        background: white;
        padding: 25px;
        border-radius: 12px;
        border-left: 5px solid #3b82f6;
        margin: 15px 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.07);
    }
    
    .alert-card {
        background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
        padding: 20px;
        border-radius: 12px;
        border-left: 5px solid #ef4444;
        margin: 15px 0;
        box-shadow: 0 4px 6px rgba(239, 68, 68, 0.2);
    }
    
    .alert-card h3 {
        color: #991b1b;
        margin-top: 0;
    }
    
    .alert-card p {
        color: #7f1d1d;
        margin: 5px 0;
    }
    
    .success-card {
        background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
        padding: 20px;
        border-radius: 12px;
        border-left: 5px solid #10b981;
        margin: 15px 0;
        box-shadow: 0 4px 6px rgba(16, 185, 129, 0.2);
    }
    
    .success-card p {
        color: #065f46;
        margin: 0;
        font-weight: 600;
        font-size: 15px;
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        font-weight: 600;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        box-shadow: 0 4px 6px rgba(59, 130, 246, 0.3);
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
        box-shadow: 0 6px 8px rgba(59, 130, 246, 0.4);
        transform: translateY(-2px);
    }
    
    /* Dataframe styling */
    div[data-testid="stDataFrame"] {
        background: white;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
    }
    
    /* Divider */
    hr {
        border: none;
        border-top: 2px solid #e2e8f0;
        margin: 30px 0;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize BigQuery Client
@st.cache_resource
def init_bigquery():
    """Initialize BigQuery client"""
    # Set credentials from environment or local file
    if not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "key.json"
    return bigquery.Client()

# Fetch Data from BigQuery
@st.cache_data(ttl=10)  # Cache for 10 seconds for near real-time updates
def fetch_data(hours=1):
    """Fetch telemetry data from BigQuery"""
    client = init_bigquery()
    
    query = f"""
    SELECT 
        device_id,
        cpu_utilization_percent,
        cpu_temperature_c,
        memory_used_percent,
        fan_speed_rpm,
        status,
        timestamp
    FROM `vital-victor-481702-k7.server_metrics.telemetry_logs`
    WHERE timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {hours} HOUR)
    ORDER BY timestamp DESC
    """
    
    try:
        df = client.query(query).to_dataframe()
        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    except Exception as e:
        st.error(f"❌ Error fetching data: {e}")
        return pd.DataFrame()

# Get Latest Metrics
def get_latest_metrics(df):
    """Extract latest metrics from dataframe"""
    if df.empty:
        return None
    
    latest = df.iloc[0]
    return {
        'device_id': latest['device_id'],
        'cpu_usage': latest['cpu_utilization_percent'],
        'cpu_temp': latest['cpu_temperature_c'],
        'memory': latest['memory_used_percent'],
        'fan_speed': latest['fan_speed_rpm'],
        'status': latest['status'],
        'timestamp': latest['timestamp']
    }

# Create Gauge Chart
def create_gauge(value, title, max_value=100, threshold_yellow=70, threshold_red=85):
    """Create a gauge chart for metrics"""
    
    # Determine color based on value
    if value >= threshold_red:
        color = "#ef4444"  # Red
    elif value >= threshold_yellow:
        color = "#f59e0b"  # Amber
    else:
        color = "#10b981"  # Green
    
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = value,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': title, 'font': {'size': 18, 'color': '#2c3e50', 'family': 'Inter'}},
        number = {'font': {'size': 42, 'color': '#1a1a1a', 'family': 'Inter'}, 'suffix': '%' if max_value == 100 else ''},
        gauge = {
            'axis': {'range': [None, max_value], 'tickwidth': 2, 'tickcolor': "#94a3b8"},
            'bar': {'color': color, 'thickness': 0.8},
            'bgcolor': "#f1f5f9",
            'borderwidth': 3,
            'bordercolor': "#cbd5e0",
            'steps': [
                {'range': [0, threshold_yellow], 'color': '#d1fae5'},
                {'range': [threshold_yellow, threshold_red], 'color': '#fed7aa'},
                {'range': [threshold_red, max_value], 'color': '#fecaca'}
            ],
            'threshold': {
                'line': {'color': "#1a1a1a", 'width': 5},
                'thickness': 0.8,
                'value': threshold_red
            }
        }
    ))
    
    fig.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font={'color': "#2c3e50", 'family': 'Inter'},
        height=280,
        margin=dict(l=20, r=20, t=60, b=20)
    )
    
    return fig

# Create Time Series Chart
def create_timeseries(df, y_column, title, color='#3b82f6'):
    """Create time series chart"""
    fig = px.line(df, x='timestamp', y=y_column, title=title)
    
    fig.update_traces(
        line_color=color,
        line_width=3,
        hovertemplate='<b>%{y:.1f}</b><br>%{x}<extra></extra>'
    )
    
    fig.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font={'color': "#2c3e50", 'family': 'Inter'},
        xaxis=dict(
            showgrid=True,
            gridcolor='#e2e8f0',
            title="Time",
            titlefont=dict(size=14, color='#475569')
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='#e2e8f0',
            title=y_column.replace('_', ' ').title(),
            titlefont=dict(size=14, color='#475569')
        ),
        hovermode='x unified',
        height=320,
        margin=dict(l=20, r=20, t=50, b=20),
        title={'font': {'size': 16, 'color': '#1e293b'}}
    )
    
    return fig

# Main Dashboard
def main():
    # Header
    st.markdown("""
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;">
            <div>
                <h1 style="margin: 0; padding: 0; display: inline-block; border-bottom: 4px solid #3b82f6; padding-bottom: 10px;">
                    🖥️ Server Health Monitoring Dashboard
                </h1>
                <p style="color: #6c757d; font-size: 14px; margin: 8px 0 0 0;">Real-time IoT monitoring powered by Google Cloud Platform</p>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Refresh button in separate row
    col_refresh = st.columns([5, 1])
    with col_refresh[1]:
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
    
    # Sidebar
    with st.sidebar:
        st.markdown("<br>", unsafe_allow_html=True)
        st.image("https://cdn-icons-png.flaticon.com/512/2282/2282188.png", width=120)
        st.markdown("### 🎛️ Control Panel")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        time_range = st.selectbox(
            "📊 Time Range",
            options=[1, 6, 12, 24, 48],
            format_func=lambda x: f"Last {x} hour{'s' if x > 1 else ''}",
            index=0
        )
        
        st.markdown("---")
        
        auto_refresh = st.checkbox("🔄 Auto-refresh (10s)", value=False)
        
        st.markdown("---")
        
        st.markdown("### ⚙️ Alert Thresholds")
        cpu_threshold = st.slider("CPU Warning %", 0, 100, 85)
        temp_threshold = st.slider("Temperature Warning °C", 0, 100, 75)
        
        st.markdown("---")
        st.caption("📡 Server Health Monitor v1.0")
        st.caption("🔧 Powered by GCP & Streamlit")
        st.caption("🎓 CPC357 IoT Assignment")
    
    # Fetch Data
    df = fetch_data(hours=time_range)
    
    if df.empty:
        st.warning("⚠️ No data available. Please check if your Raspberry Pi is sending data to Pub/Sub.")
        st.info("💡 **Tip**: Ensure the Raspberry Pi script is running and has proper GCP credentials.")
        return
    
    # Get Latest Metrics
    metrics = get_latest_metrics(df)
    
    # Device Info Banner
    st.markdown(f"""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    padding: 15px 25px; 
                    border-radius: 10px; 
                    margin-bottom: 20px;
                    box-shadow: 0 4px 6px rgba(102, 126, 234, 0.3);">
            <div style="display: flex; align-items: center; justify-content: space-between;">
                <div>
                    <p style="color: #e0e7ff; font-size: 12px; font-weight: 600; margin: 0; text-transform: uppercase; letter-spacing: 1px;">Monitoring Device</p>
                    <h2 style="color: white; font-size: 24px; font-weight: 700; margin: 5px 0 0 0;">🖥️ {metrics['device_id']}</h2>
                </div>
                <div style="text-align: right;">
                    <p style="color: #e0e7ff; font-size: 12px; font-weight: 600; margin: 0;">Last Update</p>
                    <p style="color: white; font-size: 14px; font-weight: 600; margin: 5px 0 0 0;">{metrics['timestamp'].strftime('%H:%M:%S')}</p>
                    <p style="color: #c7d2fe; font-size: 12px; margin: 0;">{metrics['timestamp'].strftime('%Y-%m-%d')}</p>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Status Banner
    if metrics['status'] == 'CRITICAL':
        st.markdown(f"""
            <div class="alert-card">
                <h3>🚨 CRITICAL ALERT DETECTED</h3>
                <p><strong>Device:</strong> {metrics['device_id']}</p>
                <p><strong>Issue:</strong> System is experiencing critical performance degradation</p>
                <p><strong>Last Updated:</strong> {metrics['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
            <div class="success-card">
                <p>✅ All systems operational | Last updated: {metrics['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Key Metrics Row
    st.subheader("📊 Real-Time Metrics")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        delta_cpu = df['cpu_utilization_percent'].iloc[0] - df['cpu_utilization_percent'].iloc[1] if len(df) > 1 else 0
        st.metric(
            label="CPU Usage",
            value=f"{metrics['cpu_usage']:.1f}%",
            delta=f"{delta_cpu:.1f}%",
            delta_color="inverse"
        )
    
    with col2:
        delta_temp = df['cpu_temperature_c'].iloc[0] - df['cpu_temperature_c'].iloc[1] if len(df) > 1 else 0
        st.metric(
            label="Temperature",
            value=f"{metrics['cpu_temp']:.1f}°C",
            delta=f"{delta_temp:.1f}°C",
            delta_color="inverse"
        )
    
    with col3:
        delta_mem = df['memory_used_percent'].iloc[0] - df['memory_used_percent'].iloc[1] if len(df) > 1 else 0
        st.metric(
            label="Memory",
            value=f"{metrics['memory']:.1f}%",
            delta=f"{delta_mem:.1f}%",
            delta_color="inverse"
        )
    
    with col4:
        st.metric(
            label="Fan Speed",
            value=f"{metrics['fan_speed']}",
            delta=None
        )
        st.caption("RPM")
    
    with col5:
        status_color = "status-optimal" if metrics['status'] == 'OPTIMAL' else "status-critical"
        st.markdown(f"""
            <div style="padding-top: 10px;">
                <p style="color: #6c757d; font-size: 14px; margin-bottom: 8px; font-weight: 600;">SYSTEM STATUS</p>
                <span class="{status_color}">{metrics['status']}</span>
            </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Gauge Charts Row
    st.subheader("🎯 Performance Gauges")
    gauge_col1, gauge_col2, gauge_col3 = st.columns(3)
    
    with gauge_col1:
        st.plotly_chart(
            create_gauge(metrics['cpu_usage'], "CPU Utilization", threshold_red=cpu_threshold),
            use_container_width=True
        )
    
    with gauge_col2:
        st.plotly_chart(
            create_gauge(metrics['cpu_temp'], "CPU Temperature (°C)", max_value=100, threshold_red=temp_threshold),
            use_container_width=True
        )
    
    with gauge_col3:
        st.plotly_chart(
            create_gauge(metrics['memory'], "Memory Usage", threshold_red=90),
            use_container_width=True
        )
    
    st.markdown("---")
    
    # Time Series Charts
    st.subheader("📈 Historical Trends")
    
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.plotly_chart(
            create_timeseries(df, 'cpu_utilization_percent', 'CPU Usage Over Time', '#3b82f6'),
            use_container_width=True
        )
        st.plotly_chart(
            create_timeseries(df, 'memory_used_percent', 'Memory Usage Over Time', '#8b5cf6'),
            use_container_width=True
        )
    
    with chart_col2:
        st.plotly_chart(
            create_timeseries(df, 'cpu_temperature_c', 'CPU Temperature Over Time', '#ef4444'),
            use_container_width=True
        )
        st.plotly_chart(
            create_timeseries(df, 'fan_speed_rpm', 'Fan Speed Over Time', '#10b981'),
            use_container_width=True
        )
    
    st.markdown("---")
    
    # Recent Events Table
    st.subheader("📋 Recent Telemetry Events")
    
    # Display last 15 events
    recent_df = df.head(15)[['timestamp', 'device_id', 'cpu_utilization_percent', 
                              'cpu_temperature_c', 'memory_used_percent', 'fan_speed_rpm', 'status']]
    recent_df.columns = ['Timestamp', 'Device ID', 'CPU %', 'Temp °C', 'Memory %', 'Fan RPM', 'Status']
    
    # Format timestamp for better readability
    recent_df['Timestamp'] = recent_df['Timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
    
    st.dataframe(
        recent_df,
        use_container_width=True,
        hide_index=True,
        height=400
    )
    
    # Statistics
    st.markdown("---")
    st.subheader("📊 Statistical Summary")
    
    stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
    
    with stat_col1:
        st.metric("Average CPU", f"{df['cpu_utilization_percent'].mean():.1f}%")
        st.metric("Peak CPU", f"{df['cpu_utilization_percent'].max():.1f}%")
    
    with stat_col2:
        st.metric("Average Temp", f"{df['cpu_temperature_c'].mean():.1f}°C")
        st.metric("Peak Temp", f"{df['cpu_temperature_c'].max():.1f}°C")
    
    with stat_col3:
        st.metric("Average Memory", f"{df['memory_used_percent'].mean():.1f}%")
        st.metric("Peak Memory", f"{df['memory_used_percent'].max():.1f}%")
    
    with stat_col4:
        critical_count = (df['status'] == 'CRITICAL').sum()
        total_records = len(df)
        uptime_pct = ((total_records - critical_count) / total_records * 100) if total_records > 0 else 0
        st.metric("Critical Events", critical_count)
        st.metric("Uptime", f"{uptime_pct:.1f}%")
    
    # Auto-refresh
    if auto_refresh:
        time.sleep(10)
        st.rerun()

if __name__ == "__main__":
    main()