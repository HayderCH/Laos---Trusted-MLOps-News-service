import requests
from src.data.ingestion import run_real_inference_test

# Run the test
print("Running inference test...")
results = run_real_inference_test(api_url="http://localhost:8000", num_samples=5)

# Send to the new endpoint
print("Storing results...")
response = requests.post(
    "http://localhost:8000/debug/store-test-results", json=results, timeout=30
)
print("Store results response:", response.json())

# Check if metrics were recorded
print("\nChecking traffic stats...")
stats_response = requests.get("http://localhost:8000/traffic-stats", timeout=10)
print("Traffic stats:", stats_response.json())
