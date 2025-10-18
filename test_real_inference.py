import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from data.ingestion import run_real_inference_test

if __name__ == "__main__":
    print("Testing real inference functionality...")
    results = run_real_inference_test(api_url="http://localhost:8000", num_samples=10)

    print("\nResults:")
    print(f"Accuracy: {results['metrics']['accuracy']:.2%}")
    print(f"Avg Latency: {results['metrics']['avg_latency']:.3f}s")
    print(f"Error Rate: {results['metrics']['error_rate']:.2%}")
    print(f"Total Samples: {results['metrics']['total_samples']}")

    print(
        f"\nCategory Distribution: {dict(results['metrics']['category_distribution'])}"
    )
    print(
        f"Version Distribution: " f"{dict(results['metrics']['version_distribution'])}"
    )

    print("\nSample Predictions:")
    for i, pred in enumerate(results["predictions"][:3]):
        print(
            f"  {i+1}. {pred['title']} -> "
            f"{pred['predicted']} (GT: {pred['ground_truth']})"
        )
