import requests
from src.data.ingestion import run_real_inference_test

# Load models
print("Loading models...")
load_resp = requests.post("http://localhost:8000/debug/load-models")
print("Load response:", load_resp.json())

# Check health
health_resp = requests.get("http://localhost:8000/health")
print("Health:", health_resp.json())

# Run test
print("Running inference test...")
results = run_real_inference_test(api_url="http://localhost:8000", num_samples=5)
print(
    f'Results: {len(results["predictions"])} predictions, '
    f'error_rate: {results["metrics"]["error_rate"]}'
)

# Store results
print("Storing results...")
store_response = requests.post(
    "http://localhost:8000/debug/store-test-results", json=results
)
print("Store response:", store_response.json())
