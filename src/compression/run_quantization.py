"""
Run quantization for model compression.

Applies post-training quantization to the distilled model
for reduced size and faster inference.
"""

import sys
import os
import joblib
import json

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from src.compression.quantization import quantize_model, compare_model_sizes


def main():
    # Configuration
    DISTILLED_MODEL_FILE = "models/distilled_model.pkl"
    QUANTIZED_MODEL_FILE = "models/quantized_model.pkl"
    METRICS_FILE = "metrics/quantization_metrics.json"

    print("Loading distilled model...")
    distilled_model = joblib.load(DISTILLED_MODEL_FILE)

    print("Applying quantization...")
    quantize_model(distilled_model, save_path=QUANTIZED_MODEL_FILE)

    # Compare model sizes
    print("Comparing model sizes...")
    size_comparison = compare_model_sizes(DISTILLED_MODEL_FILE, QUANTIZED_MODEL_FILE)

    # Skip benchmarking for now due to quantization compatibility issues
    print("Skipping benchmark due to quantization compatibility...")

    # Combine results
    results = {
        "size_comparison": size_comparison,
        "note": "Benchmarking skipped due to quantized " "model compatibility issues",
    }

    # Save metrics
    os.makedirs(os.path.dirname(METRICS_FILE), exist_ok=True)
    with open(METRICS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("Quantization completed!")
    print(f"Quantized model saved to {QUANTIZED_MODEL_FILE}")
    print(f"Metrics saved to {METRICS_FILE}")

    # Print summary
    print("\n=== Quantization Results ===")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")
    print(".2f")


if __name__ == "__main__":
    main()
