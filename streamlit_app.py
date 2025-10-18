import sys
import os
import logging
import logging.config
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import time

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from data.ingestion import run_real_inference_test

# Model color mapping for consistent chart colors
MODEL_COLORS = {
    "v1.0": "#007bff",  # Blue
    "v2.0": "#28a745",  # Green
    "v3.0": "#ffc107",  # Yellow/Orange
    "v1.0.0": "#007bff",  # Blue (alternative naming)
    "v2.0.0": "#28a745",  # Green (alternative naming)
    "v3.0.0": "#ffc107",  # Yellow/Orange (alternative naming)
}

# Configure logging
# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "format": '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}'
        },
        "standard": {"format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "level": "INFO",
        },
        "file": {
            "class": "logging.FileHandler",
            "filename": "logs/streamlit.log",
            "formatter": "json",
            "level": "INFO",
        },
    },
    "root": {"handlers": ["console", "file"], "level": "INFO"},
}

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)

# Configure page
st.set_page_config(
    page_title="Trusted News Service Dashboard",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# API Configuration
API_BASE_URL = "http://localhost:8000"

# Custom CSS for better styling
st.markdown(
    """
<style>
    /* Enhanced color scheme */
    :root {
        --primary-blue: #007bff;
        --secondary-blue: #0056b3;
        --success-green: #28a745;
        --warning-yellow: #ffc107;
        --danger-red: #dc3545;
        --light-gray: #f8f9fa;
        --medium-gray: #6c757d;
        --dark-gray: #343a40;
        --dark-text: #212529;
        --model-v1-color: #007bff;
        --model-v2-color: #28a745;
        --model-v3-color: #ffc107;
    }

    /* Main container styling */
    .main .block-container {
        padding: 2rem 3rem;
        max-width: 1200px;
    }

    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, var(--primary-blue) 0%, var(--secondary-blue) 100%);
        color: white;
        padding: 30px;
        border-radius: 15px;
        margin-bottom: 30px;
        text-align: center;
        box-shadow: 0 8px 25px rgba(0,123,255,0.3);
    }

    .main-header h1 {
        margin: 0;
        font-size: 2.5rem;
        font-weight: 700;
    }

    .main-header p {
        margin: 10px 0 0 0;
        font-size: 1.1rem;
        opacity: 0.9;
    }

    /* Metric cards */
    .metric-card {
        background: white;
        padding: 25px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        border: 1px solid #e9ecef;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        margin-bottom: 20px;
    }

    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0,0,0,0.15);
    }

    .metric-card h3 {
        color: var(--dark-text);
        margin: 0 0 15px 0;
        font-size: 1.2rem;
        font-weight: 600;
    }

    .metric-card .value {
        font-size: 2rem;
        font-weight: 700;
        color: var(--primary-blue);
        margin: 0;
    }

    .metric-card .label {
        color: var(--medium-gray);
        font-size: 0.9rem;
        margin: 5px 0 0 0;
    }

    /* Dataframe styling - improved readability */
    .dataframe {
        border-collapse: collapse !important;
        width: 100% !important;
        background: white !important;
        border-radius: 8px !important;
        overflow: hidden !important;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1) !important;
    }

    .dataframe th {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%) !important;
        color: var(--dark-text) !important;
        font-weight: 600 !important;
        border-bottom: 2px solid #dee2e6 !important;
        padding: 15px 12px !important;
        text-align: left !important;
        font-size: 0.95rem !important;
    }

    .dataframe td {
        padding: 12px !important;
        border-bottom: 1px solid #dee2e6 !important;
        color: var(--dark-text) !important;
        background: white !important;
        font-size: 0.9rem !important;
    }

    .dataframe tr:nth-child(even) {
        background-color: #f8f9fa !important;
    }

    .dataframe tr:hover {
        background-color: #e3f2fd !important;
    }

    /* Status indicators with better contrast */
    .status-healthy {
        background-color: #d4edda !important;
        color: #155724 !important;
        padding: 6px 12px !important;
        border-radius: 20px !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        border: 1px solid #c3e6cb !important;
    }

    .status-unhealthy {
        background-color: #f8d7da !important;
        color: #721c24 !important;
        padding: 6px 12px !important;
        border-radius: 20px !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        border: 1px solid #f5c6cb !important;
    }

    .status-warning {
        background-color: #fff3cd !important;
        color: #856404 !important;
        padding: 6px 12px !important;
        border-radius: 20px !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        border: 1px solid #ffeaa7 !important;
    }

    /* Enhanced chart styling */
    .plotly-graph-div {
        border-radius: 12px !important;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1) !important;
        background: white !important;
        border: 1px solid #e9ecef !important;
        margin: 20px 0 !important;
    }

    /* Custom colors for different models in charts */
    .js-plotly-plot .plotly .scatter .point {
        stroke-width: 2px;
    }

    /* Tab styling improvements */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background-color: #f8f9fa;
        padding: 8px;
        border-radius: 8px 8px 0 0;
        border-bottom: 1px solid #dee2e6;
    }

    .stTabs [data-baseweb="tab"] {
        background-color: #f8f9fa;
        border-radius: 6px 6px 0 0;
        border: 1px solid #dee2e6;
        border-bottom: none;
        padding: 12px 20px;
        font-weight: 500;
        color: var(--medium-gray);
        transition: all 0.3s ease;
    }

    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        background-color: white;
        color: var(--primary-blue);
        border-bottom: 3px solid var(--primary-blue);
        box-shadow: 0 2px 8px rgba(0,123,255,0.1);
    }

    .stTabs [data-baseweb="tab"]:hover {
        background-color: #e9ecef;
        color: var(--dark-text);
    }

    /* Button styling */
    .stButton button {
        border-radius: 8px !important;
        font-weight: 500 !important;
        transition: all 0.3s ease !important;
        border: 1px solid var(--primary-blue) !important;
        background: white !important;
        color: var(--primary-blue) !important;
    }

    .stButton button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 12px rgba(0,123,255,0.15) !important;
        background: var(--primary-blue) !important;
        color: white !important;
    }

    /* Progress bars */
    .stProgress > div > div {
        background: linear-gradient(90deg, var(--primary-blue) 0%, var(--secondary-blue) 100%) !important;
        border-radius: 10px !important;
    }

    .stProgress > div > div > div {
        background: transparent !important;
    }

    /* Experiment cards */
    .experiment-card {
        background: linear-gradient(135deg, var(--primary-blue) 0%, var(--secondary-blue) 100%);
        color: white;
        padding: 25px;
        border-radius: 15px;
        margin: 20px 0;
        box-shadow: 0 6px 20px rgba(0,123,255,0.2);
        border: none;
        transition: transform 0.3s ease;
    }

    .experiment-card:hover {
        transform: translateY(-3px);
    }

    .experiment-card h4 {
        color: white !important;
        margin: 0 0 15px 0;
        font-size: 1.3rem;
        font-weight: 600;
    }

    .experiment-card p {
        color: rgba(255,255,255,0.9) !important;
        margin: 0;
    }

    /* Sidebar improvements */
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
        padding: 20px;
    }

    /* Alert styling */
    .stAlert {
        border-radius: 8px !important;
        border: none !important;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1) !important;
    }

    /* Selectbox styling */
    .stSelectbox div[data-baseweb="select"] {
        border-radius: 8px !important;
        border: 1px solid #dee2e6 !important;
    }

    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
    }

    ::-webkit-scrollbar-track {
        background: #f1f1f1;
        border-radius: 4px;
    }

    ::-webkit-scrollbar-thumb {
        background: var(--medium-gray);
        border-radius: 4px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: var(--dark-gray);
    }
</style>
""",
    unsafe_allow_html=True,
)


def make_api_request(endpoint, method="GET", data=None):
    """Make API request with error handling"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        if method == "GET":
            response = requests.get(url, timeout=10)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=10)
        elif method == "PUT":
            response = requests.put(url, json=data, timeout=10)
        elif method == "DELETE":
            response = requests.delete(url, timeout=10)

        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API Error: {response.status_code} - {response.text}")
            return None
    except requests.exceptions.RequestException as e:
        st.error(f"Connection Error: {str(e)}")
        return None


def get_traffic_stats():
    """Get traffic statistics"""
    return make_api_request("/traffic-stats")


def get_slo_violations():
    """Get SLO violations"""
    return make_api_request("/slo-violations")


def get_alerts():
    """Get recent alerts"""
    return make_api_request("/alerts")


def get_experiments():
    """Get A/B experiments"""
    return make_api_request("/experiments")


def create_experiment(data):
    """Create new A/B experiment"""
    return make_api_request("/experiments", "POST", data)


def update_experiment(experiment_id, data):
    """Update experiment"""
    return make_api_request(f"/experiments/{experiment_id}", "PUT", data)


def get_available_versions():
    """Get available model versions"""
    stats = get_traffic_stats()
    if stats and "version_stats" in stats:
        return list(stats["version_stats"].keys())
    return []


def generate_sample_data():
    """Generate real metrics data from test inference"""
    try:
        # First ensure models are loaded
        load_result = load_models()
        if not load_result:
            return None

        # Run real inference test
        test_results = run_real_inference_test(
            api_url="http://localhost:8000",
            num_samples=500,  # Test on 500 samples for meaningful metrics
        )

        # Send results to API for storage
        response = requests.post(
            "http://localhost:8000/debug/store-test-results",
            json=test_results,
            timeout=30,
        )

        if response.status_code == 200:
            return test_results
        else:
            print(f"Failed to store test results: {response.status_code}")
            return None

    except Exception as e:
        print(f"Error in real inference test: {e}")
        return None


def load_models():
    """Load models"""
    return make_api_request("/debug/load-models", "POST")


# Sidebar
st.sidebar.title("📰 Trusted News Service")
st.sidebar.markdown("---")

# Auto-refresh toggle
auto_refresh = st.sidebar.checkbox("Auto-refresh (30s)", value=True)

# API Status
st.sidebar.markdown("### API Status")
try:
    health = make_api_request("/health")
    if health:
        st.sidebar.success("✅ API Connected")
    else:
        st.sidebar.error("❌ API Disconnected")
except Exception:
    st.sidebar.error("❌ API Disconnected")

# Main content
tab1, tab2 = st.tabs(["📊 Metrics Dashboard", "🧪 A/B Testing"])

with tab1:
    st.title("📊 System Metrics Dashboard")

    # Refresh button
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.rerun()

    with col2:
        if st.button("🚨 Check SLOs", use_container_width=True):
            st.rerun()

    with col3:
        if st.button("🎯 Run Real Inference Test", use_container_width=True):
            with st.spinner("Running real inference test on AG News dataset..."):
                load_result = load_models()
                if load_result:
                    gen_result = generate_sample_data()
                    if gen_result:
                        st.success("✅ Real inference test completed successfully!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("❌ Failed to run real inference test")
                else:
                    st.error("❌ Failed to load models")

    # Get data
    traffic_stats = get_traffic_stats()
    slo_data = get_slo_violations()
    alerts_data = get_alerts()

    if not traffic_stats or not traffic_stats.get("version_stats"):
        st.warning("⚠️ No traffic data available.")
        st.warning("Click 'Run Real Inference Test' to populate the dashboard.")
        st.info("💡 This will run actual predictions on AG News test data")
        st.info("and generate authentic metrics from real model inference.")
        st.stop()  # Stop execution instead of return

    # Calculate total requests from version stats
    version_stats = traffic_stats.get("version_stats", {})
    total_requests = sum(stats.get("requests", 0) for stats in version_stats.values())
    active_versions = traffic_stats.get("active_versions", 0)
    total_versions = traffic_stats.get("total_versions", 0)

    # System Overview
    st.subheader("📊 System Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Requests", f"{total_requests:,}")

    with col2:
        st.metric("Active Versions", f"{active_versions}/{total_versions}")

    with col3:
        avg_latency = sum(
            stats.get("avg_latency", 0) * stats.get("requests", 1)
            for stats in version_stats.values()
        ) / max(total_requests, 1)
        st.metric("Avg Latency", f"{avg_latency:.3f}s")

    with col4:
        avg_accuracy = sum(
            stats.get("accuracy", 0) * stats.get("requests", 1)
            for stats in version_stats.values()
        ) / max(total_requests, 1)
        st.metric("Avg Accuracy", f"{avg_accuracy:.1%}")

    # Traffic Distribution
    st.subheader("🚦 Traffic Distribution")

    # Create traffic distribution data
    traffic_data = []
    colors = []
    for version, stats in version_stats.items():
        weight = stats.get("weight", 0)
        req_count = stats.get("requests", 0)  # Rename to avoid conflict
        actual_percentage = (req_count / max(total_requests, 1)) * 100
        target_percentage = weight * 100

        traffic_data.append(
            {
                "Version": version,
                "Requests": req_count,
                "Actual %": round(actual_percentage, 1),
                "Target %": round(target_percentage, 1),
                "Difference": round(actual_percentage - target_percentage, 1),
                "Enabled": stats.get("enabled", True),
            }
        )

        # Color coding based on performance
        if abs(actual_percentage - target_percentage) > 5:
            colors.append("#ff6b6b")  # Red for significant deviation
        elif abs(actual_percentage - target_percentage) > 2:
            colors.append("#ffa726")  # Orange for moderate deviation
        else:
            colors.append("#66bb6a")  # Green for good alignment

    if traffic_data:
        # Traffic distribution chart
        fig = px.pie(
            traffic_data,
            values="Requests",
            names="Version",
            title="Traffic Distribution by Version",
            color_discrete_sequence=colors,
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, key="traffic_pie_chart")

        # Traffic distribution table
        df_traffic = pd.DataFrame(traffic_data)
        st.dataframe(
            df_traffic.style.apply(
                lambda x: [
                    (
                        "background-color: #ffcccc"
                        if x["Difference"] > 5
                        else (
                            "background-color: #ffeaa7"
                            if x["Difference"] > 2
                            else "background-color: #d4edda"
                        )
                    )
                    for _ in x
                ],
                axis=1,
            ),
            width="stretch",
        )

    # SLO Violations Alert
    if slo_data and slo_data.get("violations_found"):
        st.error("🚨 SLO Violations Detected!")
        violations = slo_data.get("violations", {})
        for version, violation_list in violations.items():
            with st.expander(f"Version {version} Violations"):
                for violation in violation_list:
                    st.write(f"• {violation}")

    # Version Performance Table
    st.subheader("📈 Version Performance")

    version_data = []
    for version, stats in version_stats.items():
        version_data.append(
            {
                "Version": version,
                "Requests": stats.get("requests", 0),
                "Accuracy": stats.get("accuracy", 0),
                "Avg Latency": stats.get("avg_latency", 0),
                "Error Rate": stats.get("error_rate", 0),
                "Healthy": "✅" if stats.get("is_healthy", True) else "❌",
                "Weight": stats.get("weight", 0),
            }
        )

    if version_data:
        df = pd.DataFrame(version_data)

        # Performance comparison charts
        col1, col2 = st.columns(2)

        with col1:
            fig = px.bar(
                df,
                x="Version",
                y="Requests",
                title="Requests per Version",
                color="Version",
                color_discrete_map=MODEL_COLORS,
                text="Requests",
            )
            fig.update_traces(textposition="outside")
            st.plotly_chart(fig, key="requests_bar_chart")

        with col2:
            fig = px.bar(
                df,
                x="Version",
                y="Accuracy",
                title="Accuracy per Version",
                color="Version",
                color_discrete_map=MODEL_COLORS,
                text=df["Accuracy"].round(3),
            )
            fig.update_traces(textposition="outside")
            fig.add_hline(
                y=0.8,
                line_dash="dash",
                line_color="red",
                annotation_text="SLO Threshold",
            )
            st.plotly_chart(fig, key="accuracy_bar_chart")

        # Detailed performance table
        st.dataframe(
            df.style.format(
                {
                    "Accuracy": "{:.1%}",
                    "Avg Latency": "{:.3f}s",
                    "Error Rate": "{:.1%}",
                    "Weight": "{:.0%}",
                }
            ).apply(
                lambda x: [
                    (
                        "background-color: #ffcccc"
                        if x["Error Rate"] > 0.05
                        else (
                            "background-color: #ffeaa7"
                            if x["Accuracy"] < 0.8
                            else "background-color: #d4edda"
                        )
                    )
                    for _ in x
                ],
                axis=1,
            ),
            width="stretch",
        )

        # Latency vs Accuracy scatter plot
        st.subheader("🎯 Performance Analysis")
        fig = px.scatter(
            df,
            x="Avg Latency",
            y="Accuracy",
            size="Requests",
            color="Version",
            color_discrete_map=MODEL_COLORS,
            title="Latency vs Accuracy (bubble size = request volume)",
            labels={"Avg Latency": "Average Latency (s)", "Accuracy": "Accuracy"},
        )
        fig.add_hline(
            y=0.8, line_dash="dash", line_color="red", annotation_text="SLO Threshold"
        )
        fig.update_layout(
            xaxis_title="Average Latency (seconds)", yaxis_title="Accuracy"
        )
        st.plotly_chart(fig, key="performance_scatter_chart")

    with tab2:
        st.title("🧪 A/B Testing Management")

        # Get experiments data
        experiments_data = get_experiments()

        # Get traffic stats for version comparison
        traffic_stats = get_traffic_stats()
        version_stats = traffic_stats.get("version_stats", {}) if traffic_stats else {}

        # Experiments overview
        st.subheader("🔍 Experiments Overview")

        if (
            experiments_data
            and isinstance(experiments_data, list)
            and len(experiments_data) > 0
        ):
            for experiment in experiments_data:
                experiment_id = experiment.get("id")
                name = experiment.get("name", "Unknown")
                status = experiment.get("status", "unknown")
                control_version = experiment.get("control_version")
                test_versions = experiment.get("test_versions", [])
                traffic_percentage = experiment.get("traffic_percentage", 0)
                target_sample_size = experiment.get("target_sample_size", 0)
                primary_metric = experiment.get("primary_metric", "accuracy")
                participants = experiment.get("participants", 0)
                winner = experiment.get("winner")

                # Status emoji
                status_emoji = {
                    "draft": "📝",
                    "running": "🟢",
                    "completed": "✅",
                    "stopped": "🛑",
                }.get(status, "❓")

                # Experiment card
                with st.expander(
                    f"{status_emoji} {name} (ID: {experiment_id})", expanded=False
                ):
                    col1, col2 = st.columns(2)

                    with col1:
                        st.write(f"**Status:** {status_emoji} {status.title()}")
                        st.write(f"**Control Version:** {control_version}")
                        st.write(f"**Test Versions:** {', '.join(test_versions)}")
                        st.write(f"**Traffic Allocation:** {traffic_percentage:.1%}")
                        st.write(f"**Target Sample Size:** {target_sample_size:,}")

                    with col2:
                        st.write(f"**Primary Metric:** {primary_metric}")
                        st.write(f"**Participants:** {participants}")
                        if winner:
                            st.write(f"**Winner:** {winner}")
                        st.write(
                            f"**Progress:** {participants}/{target_sample_size} samples"
                        )

                    # Version performance comparison
                    if control_version and test_versions:
                        st.subheader("📊 Version Performance Comparison")

                        # Get stats for control version
                        control_stats = version_stats.get(control_version, {})

                        if control_stats:
                            # Create comparison data
                            comparison_data = {
                                "version": [control_version],
                                "requests": [control_stats.get("requests", 0)],
                                "accuracy": [control_stats.get("accuracy", 0)],
                                "avg_latency": [control_stats.get("avg_latency", 0)],
                                "error_rate": [control_stats.get("error_rate", 0)],
                            }

                            # Add test versions
                            for test_version in test_versions:
                                test_stats = version_stats.get(test_version, {})
                                if test_stats:
                                    comparison_data["version"].append(test_version)
                                    comparison_data["requests"].append(
                                        test_stats.get("requests", 0)
                                    )
                                    comparison_data["accuracy"].append(
                                        test_stats.get("accuracy", 0)
                                    )
                                    comparison_data["avg_latency"].append(
                                        test_stats.get("avg_latency", 0)
                                    )
                                    comparison_data["error_rate"].append(
                                        test_stats.get("error_rate", 0)
                                    )

                            if len(comparison_data["version"]) > 1:
                                comparison_df = pd.DataFrame(comparison_data)

                                # primary_column is now primary_metric since column names are lowercase
                                primary_column = primary_metric

                                # Performance metrics table
                                st.dataframe(
                                    comparison_df.style.format(
                                        {
                                            "accuracy": "{:.1%}",
                                            "avg_latency": "{:.3f}s",
                                            "error_rate": "{:.1%}",
                                            "requests": "{:,}",
                                        }
                                    ).apply(
                                        lambda x: [
                                            (
                                                "background-color: #d4edda"  # Light green for best
                                                if x.name
                                                == comparison_df[
                                                    primary_column
                                                ].idxmax()
                                                else ""
                                            )
                                            for _ in x
                                        ],
                                        axis=1,
                                    ),
                                    width="stretch",
                                )

                                # Performance visualization
                                col1, col2 = st.columns(2)

                                with col1:
                                    fig = px.bar(
                                        comparison_df,
                                        x="version",
                                        y=primary_column,
                                        title=f"{primary_column.replace('_', ' ').title()} by Version",
                                        color="version",
                                        color_discrete_map=MODEL_COLORS,
                                    )
                                    st.plotly_chart(
                                        fig,
                                        key=f"{experiment_id}_primary_metric_chart",
                                    )

                                with col2:
                                    fig = px.bar(
                                        comparison_df,
                                        x="version",
                                        y="avg_latency",
                                        title="Avg Latency by Version",
                                        color="version",
                                        color_discrete_map=MODEL_COLORS,
                                    )
                                    st.plotly_chart(
                                        fig,
                                        key=f"{experiment_id}_latency_chart",
                                    )
                            else:
                                st.info(
                                    "📊 Waiting for traffic data to compare versions..."
                                )
                        else:
                            st.info(
                                "📊 No traffic data available yet for version comparison."
                            )

                    # Experiment controls
                    if status == "draft":
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.button(
                                f"🚀 Start {experiment_id}",
                                key=f"start_{experiment_id}",
                            ):
                                result = make_api_request(
                                    f"/experiments/{experiment_id}/start", "POST"
                                )
                                if result:
                                    st.success("✅ Experiment started!")
                                    time.sleep(1)
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to start experiment")

                        with col2:
                            if st.button(
                                f"🗑️ Delete {experiment_id}",
                                key=f"delete_{experiment_id}",
                            ):
                                result = make_api_request(
                                    f"/experiments/{experiment_id}", "DELETE"
                                )
                                if result:
                                    st.success("✅ Experiment deleted!")
                                    time.sleep(1)
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to delete experiment")

                    elif status == "running":
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button(
                                f"🛑 Stop {experiment_id}", key=f"stop_{experiment_id}"
                            ):
                                result = make_api_request(
                                    f"/experiments/{experiment_id}/stop", "POST"
                                )
                                if result:
                                    st.success("✅ Experiment stopped!")
                                    time.sleep(1)
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to stop experiment")

                        with col2:
                            if winner:
                                if st.button(
                                    f"📊 View Results {experiment_id}",
                                    key=f"results_{experiment_id}",
                                ):
                                    st.info(f"🏆 Winner: {winner}")
                                    st.info(
                                        "Detailed statistical analysis would be shown here."
                                    )

        else:
            st.info(
                "ℹ️ No experiments found. Create a new experiment below to start A/B testing."
            )

        # Create or update experiment
        st.subheader("➕ Create / Update Experiment")

        with st.form("experiment_form"):
            experiment_name = st.text_input("Experiment Name", max_chars=50)
            experiment_description = st.text_area(
                "Description",
                placeholder="Describe the experiment goals and hypothesis...",
                height=100,
            )
            version_a = st.selectbox(
                "Control Version (A)",
                options=get_available_versions(),
                index=0,
                help="The baseline version to compare against",
            )
            version_b = st.selectbox(
                "Test Version (B)",
                options=get_available_versions(),
                index=1 if len(get_available_versions()) > 1 else 0,
                help="The version to test against the control",
            )
            traffic_percentage = st.slider(
                "Traffic Allocation (%)",
                1,
                100,
                10,
                help="Percentage of traffic to allocate to this experiment",
            )
            target_sample_size = st.number_input(
                "Target Sample Size",
                min_value=100,
                max_value=10000,
                value=1000,
                help="Minimum number of samples needed for statistical significance",
            )
            primary_metric = st.selectbox(
                "Primary Metric",
                options=["accuracy", "latency", "error_rate"],
                index=0,
                help="The main metric to optimize for",
            )

            submit_button = st.form_submit_button("🚀 Create Experiment")

            if submit_button:
                if not experiment_name:
                    st.error("❌ Experiment Name is required.")
                elif not experiment_description:
                    st.error("❌ Experiment Description is required.")
                elif version_a == version_b:
                    st.error("❌ Control and Test versions must be different.")
                else:
                    # Prepare data matching API expectations
                    experiment_data = {
                        "name": experiment_name,
                        "description": experiment_description,
                        "control_version": version_a,
                        "test_versions": [version_b],
                        "traffic_percentage": traffic_percentage
                        / 100.0,  # Convert to decimal
                        "target_sample_size": target_sample_size,
                        "primary_metric": primary_metric,
                    }

                    # Create new experiment
                    result = create_experiment(experiment_data)
                    if result:
                        st.success("✅ Experiment created successfully!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("❌ Failed to create experiment.")

        # Edit or delete experiment
        st.subheader("✏️ Edit / Delete Experiment")

        if experiments_data and isinstance(experiments_data, list):
            experiment_ids = [exp.get("id") for exp in experiments_data]
            selected_experiment_id = st.selectbox(
                "Select Experiment to Edit/Delete",
                options=[None] + experiment_ids,
                format_func=lambda x: (
                    f"Experiment ID: {x}" if x else "No experiment selected"
                ),
            )

            if selected_experiment_id:
                # Find selected experiment data
                selected_experiment = next(
                    (
                        exp
                        for exp in experiments_data
                        if exp.get("id") == selected_experiment_id
                    ),
                    None,
                )

                if selected_experiment:
                    st.write(
                        f"**Editing Experiment:** {selected_experiment.get('name')} (ID: {selected_experiment_id})"
                    )

                    # Prefill form fields
                    st.session_state.editing_experiment_id = selected_experiment_id
                    experiment_name = st.text_input(
                        "Experiment Name",
                        value=selected_experiment.get("name"),
                        max_chars=50,
                    )
                    experiment_description = st.text_area(
                        "Description",
                        value=selected_experiment.get("description", ""),
                        height=100,
                    )
                    version_a = st.selectbox(
                        "Control Version (A)",
                        options=get_available_versions(),
                        index=0,
                    )
                    version_b = st.selectbox(
                        "Test Version (B)",
                        options=get_available_versions(),
                        index=1 if len(get_available_versions()) > 1 else 0,
                    )
                    traffic_percentage = st.slider(
                        "Traffic Allocation (%)",
                        1,
                        100,
                        10,
                    )
                    target_sample_size = st.number_input(
                        "Target Sample Size",
                        min_value=100,
                        max_value=10000,
                        value=1000,
                    )
                    primary_metric = st.selectbox(
                        "Primary Metric",
                        options=["accuracy", "latency", "error_rate"],
                        index=0,
                    )

                    # Update experiment button
                    if st.button("💾 Update Experiment", use_container_width=True):
                        if not experiment_name:
                            st.error("❌ Experiment Name is required.")
                        else:
                            # Prepare data
                            experiment_data = {
                                "name": experiment_name,
                                "description": experiment_description,
                                "version_a": version_a,
                                "version_b": version_b,
                                "traffic_allocation": {
                                    version_a: traffic_percentage,
                                    version_b: 100 - traffic_percentage,
                                },
                                "target_sample_size": target_sample_size,
                                "primary_metric": primary_metric,
                            }

                            # Update experiment
                            result = update_experiment(
                                selected_experiment_id, experiment_data
                            )
                            if result:
                                st.success("✅ Experiment updated successfully!")
                                st.session_state.editing_experiment_id = None
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error("❌ Failed to update experiment.")

                    # Delete experiment button
                    if "confirm_delete" not in st.session_state:
                        st.session_state.confirm_delete = False

                    if st.button(
                        "🗑️ Delete Experiment",
                        use_container_width=True,
                        key="delete_experiment",
                    ):
                        st.session_state.confirm_delete = True

                    if st.session_state.confirm_delete:
                        st.warning(
                            "⚠️ Are you sure you want to delete this experiment? This action cannot be undone."
                        )
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("✅ Yes, Delete", key="confirm_delete_yes"):
                                # Delete experiment
                                result = make_api_request(
                                    f"/experiments/{selected_experiment_id}", "DELETE"
                                )
                                if result:
                                    st.success("✅ Experiment deleted successfully!")
                                    st.session_state.editing_experiment_id = None
                                    st.session_state.confirm_delete = False
                                    time.sleep(1)
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to delete experiment.")
                        with col2:
                            if st.button("❌ Cancel", key="confirm_delete_cancel"):
                                st.session_state.confirm_delete = False
                                st.rerun()
        else:
            st.info(
                "ℹ️ No experiments found. Create a new experiment to start A/B testing."
            )
