from src.data.ingestion import run_real_inference_test

print("Running real inference test...")
results = run_real_inference_test(api_url="http://localhost:8000", num_samples=10)

print("Test completed!")
print(f'Accuracy: {results["metrics"]["accuracy"]:.2%}')
print(f'Avg Latency: {results["metrics"]["avg_latency"]:.3f}s')
print(f'Error Rate: {results["metrics"]["error_rate"]:.2%}')
print(f'Total predictions: {len(results["predictions"])}')

# Show first few predictions
print("\nFirst 3 predictions:")
for i, pred in enumerate(results["predictions"][:3]):
    print(
        f"{i+1}. {pred['title']} -> {pred['predicted']} "
        f"(ground truth: {pred['ground_truth']})"
    )
