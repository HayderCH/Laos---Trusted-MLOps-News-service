"""
ONNX export utilities for model deployment.

Exports PyTorch models to ONNX format for cross-platform inference.
"""

import torch
import torch.onnx
import os
from typing import Optional, Dict, Any


def export_to_onnx(
    model: torch.nn.Module,
    sample_input: torch.Tensor,
    onnx_path: str,
    input_names: Optional[list] = None,
    output_names: Optional[list] = None,
    dynamic_axes: Optional[Dict[str, Dict[int, str]]] = None,
    opset_version: int = 11,
) -> bool:
    """
    Export a PyTorch model to ONNX format.

    Args:
        model: PyTorch model to export
        sample_input: Sample input tensor for tracing
        onnx_path: Path to save ONNX model
        input_names: Names for input tensors
        output_names: Names for output tensors
        dynamic_axes: Dynamic axes specification for variable-sized inputs
        opset_version: ONNX opset version

    Returns:
        True if export successful, False otherwise
    """
    try:
        model.eval()

        # Default names if not provided
        if input_names is None:
            input_names = ["input"]
        if output_names is None:
            output_names = ["output"]

        # Export to ONNX
        torch.onnx.export(
            model,
            sample_input,
            onnx_path,
            export_params=True,
            verbose=False,
            input_names=input_names,
            output_names=output_names,
            dynamic_axes=dynamic_axes,
            opset_version=opset_version,
        )

        print(f"Model exported to ONNX: {onnx_path}")
        return True

    except Exception as e:
        print(f"ONNX export failed: {e}")
        return False


def get_onnx_model_info(onnx_path: str) -> Dict[str, Any]:
    """
    Get information about an ONNX model.

    Args:
        onnx_path: Path to ONNX model

    Returns:
        Dictionary with model information
    """
    if not os.path.exists(onnx_path):
        return {"error": f"ONNX file not found: {onnx_path}"}

    try:
        import onnxruntime as ort

        # Load ONNX model
        session = ort.InferenceSession(onnx_path)

        # Get input/output info
        inputs = []
        for inp in session.get_inputs():
            inputs.append({"name": inp.name, "shape": inp.shape, "type": inp.type})

        outputs = []
        for out in session.get_outputs():
            outputs.append({"name": out.name, "shape": out.shape, "type": out.type})

        # Get file size
        size_bytes = os.path.getsize(onnx_path)
        size_kb = size_bytes / 1024
        size_mb = size_kb / 1024

        return {
            "path": onnx_path,
            "size_bytes": size_bytes,
            "size_kb": round(size_kb, 2),
            "size_mb": round(size_mb, 4),
            "inputs": inputs,
            "outputs": outputs,
            "opset_version": session.get_modelmeta().custom_metadata_map.get(
                "opset_version", "unknown"
            ),
        }

    except ImportError:
        # ONNX Runtime not available, just return file size
        size_bytes = os.path.getsize(onnx_path)
        size_kb = size_bytes / 1024
        size_mb = size_kb / 1024

        return {
            "path": onnx_path,
            "size_bytes": size_bytes,
            "size_kb": round(size_kb, 2),
            "size_mb": round(size_mb, 4),
            "note": "ONNX Runtime not available for detailed analysis",
        }
    except Exception as e:
        return {"error": f"Failed to analyze ONNX model: {e}"}


def benchmark_onnx_inference(
    onnx_path: str, sample_input: torch.Tensor, num_runs: int = 100
) -> Dict[str, float]:
    """
    Benchmark ONNX model inference speed.

    Args:
        onnx_path: Path to ONNX model
        sample_input: Sample input tensor
        num_runs: Number of inference runs

    Returns:
        Dictionary with timing results
    """
    try:
        import onnxruntime as ort
        import time

        # Load ONNX model
        session = ort.InferenceSession(onnx_path)

        # Prepare input
        input_name = session.get_inputs()[0].name
        input_data = sample_input.numpy()

        # Warmup
        for _ in range(10):
            session.run(None, {input_name: input_data})

        # Benchmark
        start_time = time.time()

        for _ in range(num_runs):
            session.run(None, {input_name: input_data})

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

    except ImportError:
        return {"error": "ONNX Runtime not available for benchmarking"}
    except Exception as e:
        return {"error": f"Benchmarking failed: {e}"}


def create_onnx_export_pipeline(
    pytorch_model_path: str, onnx_path: str, sample_input_shape: tuple = (1, 512)
) -> bool:
    """
    Complete pipeline to export PyTorch model to ONNX.

    Args:
        pytorch_model_path: Path to PyTorch model (.pkl)
        onnx_path: Path to save ONNX model
        sample_input_shape: Shape of sample input tensor

    Returns:
        True if export successful
    """
    try:
        import joblib

        # Load PyTorch model
        model = joblib.load(pytorch_model_path)

        # Move model to CPU for ONNX export
        model = model.to("cpu")

        # Create sample input
        sample_input = torch.randn(*sample_input_shape)

        # Export to ONNX
        success = export_to_onnx(
            model=model,
            sample_input=sample_input,
            onnx_path=onnx_path,
            input_names=["text_features"],
            output_names=["logits"],
            dynamic_axes={
                "text_features": {0: "batch_size"},
                "logits": {0: "batch_size"},
            },
        )

        return success

    except Exception as e:
        print(f"ONNX export pipeline failed: {e}")
        return False
