"""
Run ONNX export for model deployment.

Exports the quantized model to ONNX format for cross-platform CPU inference.
"""

import sys
import os
import torch
import json

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from src.compression.onnx_export import (
    create_onnx_export_pipeline,
    get_onnx_model_info,
    benchmark_onnx_inference,
)


def main():
    # Configuration
    DISTILLED_MODEL_FILE = "models/distilled_model.pkl"
    ONNX_MODEL_FILE = "models/model.onnx"
    METRICS_FILE = "metrics/onnx_metrics.json"

    print("Starting ONNX export...")

    # Export to ONNX
    success = create_onnx_export_pipeline(
        pytorch_model_path=DISTILLED_MODEL_FILE,
        onnx_path=ONNX_MODEL_FILE,
        sample_input_shape=(1, 512),  # CLIP text feature dimension
    )

    if not success:
        print("ONNX export failed!")
        return

    # Get ONNX model info
    print("Analyzing ONNX model...")
    onnx_info = get_onnx_model_info(ONNX_MODEL_FILE)

    # Benchmark ONNX inference
    print("Benchmarking ONNX inference...")
    sample_input = torch.randn(1, 512)
    benchmark_results = benchmark_onnx_inference(
        ONNX_MODEL_FILE, sample_input, num_runs=100
    )

    # Combine results
    results = {
        "onnx_info": onnx_info,
        "benchmark": benchmark_results,
        "export_success": success,
    }

    # Save metrics
    os.makedirs(os.path.dirname(METRICS_FILE), exist_ok=True)
    with open(METRICS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("ONNX export completed!")
    print(f"ONNX model saved to {ONNX_MODEL_FILE}")
    print(f"Metrics saved to {METRICS_FILE}")

    # Print summary
    if "size_kb" in onnx_info:
        print(".2f")
    if "error" not in benchmark_results:
        print(".2f")


if __name__ == "__main__":
    main()
