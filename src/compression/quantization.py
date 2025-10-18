"""
Quantization utilities for model compression.

Implements post-training quantization to reduce model size
and improve inference speed.
"""

import torch
import torch.nn as nn
from torch.quantization import quantize_dynamic
import joblib
import os
from typing import Dict, Any


def quantize_model(
    model: nn.Module, save_path: str = "models/quantized_model.pkl"
) -> nn.Module:
    """
    Apply dynamic quantization to a PyTorch model.

    Args:
        model: The model to quantize
        save_path: Path to save the quantized model

    Returns:
        Quantized model
    """
    # Apply dynamic quantization to Linear layers
    quantized_model = quantize_dynamic(
        model,
        {nn.Linear},  # Quantize Linear layers
        dtype=torch.qint8,  # Use 8-bit quantization
    )

    # Save quantized model
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    joblib.dump(quantized_model, save_path)

    print(f"Quantized model saved to {save_path}")
    return quantized_model


def get_model_size_info(model_path: str) -> Dict[str, Any]:
    """
    Get size information for a saved model.

    Args:
        model_path: Path to the saved model

    Returns:
        Dictionary with size information
    """
    if not os.path.exists(model_path):
        return {"error": f"Model file not found: {model_path}"}

    size_bytes = os.path.getsize(model_path)
    size_kb = size_bytes / 1024
    size_mb = size_kb / 1024

    return {
        "path": model_path,
        "size_bytes": size_bytes,
        "size_kb": round(size_kb, 2),
        "size_mb": round(size_mb, 4),
    }


def compare_model_sizes(*model_paths: str) -> Dict[str, Any]:
    """
    Compare sizes of multiple models.

    Args:
        *model_paths: Paths to model files

    Returns:
        Comparison dictionary
    """
    results = {}
    for path in model_paths:
        results[os.path.basename(path)] = get_model_size_info(path)

    return results


def benchmark_inference_speed(
    model: nn.Module, input_tensor: torch.Tensor, num_runs: int = 100
) -> Dict[str, float]:
    """
    Benchmark inference speed of a model.

    Args:
        model: The model to benchmark
        input_tensor: Sample input tensor
        num_runs: Number of inference runs

    Returns:
        Dictionary with timing results
    """
    model.eval()
    try:
        device = next(model.parameters()).device
    except StopIteration:
        # Model has no parameters (e.g., quantized model), use CPU
        device = torch.device("cpu")

    # Warmup
    with torch.no_grad():
        for _ in range(10):
            _ = model(input_tensor.to(device))

    # Benchmark
    import time

    start_time = time.time()

    with torch.no_grad():
        for _ in range(num_runs):
            _ = model(input_tensor.to(device))

    end_time = time.time()

    total_time = end_time - start_time
    avg_time = total_time / num_runs
    fps = 1.0 / avg_time if avg_time > 0 else float("inf")

    return {
        "total_time": round(total_time, 4),
        "avg_time_per_inference": round(avg_time, 6),
        "fps": round(fps, 2),
        "num_runs": num_runs,
    }
