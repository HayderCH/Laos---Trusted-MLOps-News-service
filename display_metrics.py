import requests

# Check current traffic stats
stats_resp = requests.get("http://localhost:8000/traffic-stats")
stats = stats_resp.json()

print("Current Real Metrics:")
print("===================")
for version, data in stats["version_stats"].items():
    print(f"{version}:")
    print(f'  Requests: {data["requests"]}')
    print(f'  Accuracy: {data["accuracy"]:.2%}')
    print(f'  Avg Latency: {data["avg_latency"]:.3f}s')
    print(f'  Error Rate: {data["error_rate"]:.2%}')
    print(f'  Healthy: {data["is_healthy"]}')
    print()
