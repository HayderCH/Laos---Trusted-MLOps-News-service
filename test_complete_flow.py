import requests
from src.data.ingestion import run_real_inference_test

print("Running real inference test...")
results = run_real_inference_test(api_url="http://localhost:8000", num_samples=50)

print("Storing results...")
store_response = requests.post(
    "http://localhost:8000/debug/store-test-results", json=results
)
print("Store response:", store_response.json())

print("Checking traffic stats...")
stats_response = requests.get("http://localhost:8000/traffic-stats")
stats = stats_response.json()
print("Traffic stats updated!")
for version, data in stats["version_stats"].items():
    print(
        f'{version}: {data["requests"]} requests, '
        f'{data["accuracy"]:.2%} accuracy, '
        f'{data["avg_latency"]:.3f}s latency'
    )
