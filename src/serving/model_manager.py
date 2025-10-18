"""
Model manager for CPU/GPU fallback serving.

Automatically selects the best available model based on hardware:
- GPU available: PyTorch model (faster inference)
- CPU only: ONNX model (cross-platform, compressed)
"""

import torch
import joblib
from transformers import CLIPProcessor, CLIPModel
from typing import Dict, Any, Tuple
import os
import logging

logger = logging.getLogger(__name__)


class ModelManager:
    """
    Manages model loading and inference with automatic hardware detection.

    Supports fallback from GPU PyTorch models to CPU ONNX models.
    """

    def __init__(
        self,
        pytorch_model_path: str = "models/distilled_model.pkl",
        onnx_model_path: str = "models/model.onnx",
        clip_model_name: str = "openai/clip-vit-base-patch32",
    ):
        self.pytorch_model_path = pytorch_model_path
        self.onnx_model_path = onnx_model_path
        self.clip_model_name = clip_model_name

        # Model components
        self.pytorch_model = None
        self.onnx_session = None
        self.clip_model = None
        self.processor = None
        self.device = None
        self.use_onnx = False

        # Label mapping
        self.label_map = {0: "World", 1: "Sports", 2: "Business", 3: "Sci/Tech"}

    def load_models(self) -> bool:
        """
        Load models with automatic hardware detection and fallback.

        Returns:
            True if at least one model loaded successfully
        """
        try:
            gpu_available = torch.cuda.is_available()
            self.device = torch.device("cuda" if gpu_available else "cpu")

            gpu_status = "available" if gpu_available else "unavailable"
            logger.info(f"Hardware detection: GPU={gpu_status}")

            # Load CLIP processor (always needed)
            self.processor = CLIPProcessor.from_pretrained(self.clip_model_name)

            # Try to load PyTorch model first (GPU preferred)
            if gpu_available and os.path.exists(self.pytorch_model_path):
                try:
                    logger.info("Loading PyTorch model for GPU inference...")
                    self.clip_model = CLIPModel.from_pretrained(self.clip_model_name)
                    self.pytorch_model = joblib.load(self.pytorch_model_path)

                    # Move to GPU
                    self.clip_model.to(self.device)
                    self.pytorch_model.to(self.device)

                    self.clip_model.eval()
                    self.pytorch_model.eval()

                    self.use_onnx = False
                    logger.info("PyTorch model loaded successfully (GPU mode)")
                    return True

                except Exception as e:
                    logger.warning(f"Failed to load PyTorch model: {e}")

            # Fallback to ONNX model (CPU)
            if os.path.exists(self.onnx_model_path):
                try:
                    logger.info("Loading ONNX model for CPU inference...")
                    import onnxruntime as ort

                    # Use GPU if available, otherwise CPU
                    if gpu_available:
                        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
                    else:
                        providers = ["CPUExecutionProvider"]
                    self.onnx_session = ort.InferenceSession(
                        self.onnx_model_path, providers=providers
                    )

                    # Load CLIP for CPU feature extraction
                    self.clip_model = CLIPModel.from_pretrained(self.clip_model_name)
                    self.clip_model.to("cpu")  # ONNX runs on CPU
                    self.clip_model.eval()

                    self.use_onnx = True
                    logger.info("ONNX model loaded successfully (CPU mode)")
                    return True

                except ImportError:
                    logger.error("ONNX Runtime not available for CPU fallback")
                except Exception as e:
                    logger.error(f"Failed to load ONNX model: {e}")

            # Last resort: try PyTorch on CPU
            if os.path.exists(self.pytorch_model_path):
                try:
                    logger.info("Loading PyTorch model for CPU inference...")
                    self.clip_model = CLIPModel.from_pretrained(self.clip_model_name)
                    self.pytorch_model = joblib.load(self.pytorch_model_path)

                    # Keep on CPU
                    self.device = torch.device("cpu")
                    self.clip_model.to(self.device)
                    self.pytorch_model.to(self.device)

                    self.clip_model.eval()
                    self.pytorch_model.eval()

                    self.use_onnx = False
                    logger.info("PyTorch model loaded successfully (CPU mode)")
                    return True

                except Exception as e:
                    logger.error(f"Failed to load PyTorch model on CPU: {e}")

            logger.error("No models could be loaded!")
            return False

        except Exception as e:
            logger.error(f"Error in load_models: {e}")
            return False

    def predict(self, text: str) -> Tuple[str, float]:
        """
        Make prediction for input text.

        Args:
            text: Input text to classify

        Returns:
            Tuple of (predicted_category, confidence_score)
        """
        if self.use_onnx:
            return self._predict_onnx(text)
        else:
            return self._predict_pytorch(text)

    def _predict_pytorch(self, text: str) -> Tuple[str, float]:
        """PyTorch model prediction."""
        try:
            # Process text
            inputs = self.processor(
                text=text,
                return_tensors="pt",
                padding="max_length",
                truncation=True,
                max_length=77,
            )

            input_ids = inputs["input_ids"].to(self.device)
            attention_mask = inputs["attention_mask"].to(self.device)

            with torch.no_grad():
                text_features = self.clip_model.get_text_features(
                    input_ids, attention_mask
                )
                logits = self.pytorch_model(text_features)
                probs = torch.softmax(logits, dim=1)
                pred_class = torch.argmax(logits, dim=1).item()
                confidence = probs[0][pred_class].item()

            category = self.label_map.get(pred_class, "Unknown")
            return category, confidence

        except Exception as e:
            logger.error(f"PyTorch prediction error: {e}")
            raise

    def _predict_onnx(self, text: str) -> Tuple[str, float]:
        """ONNX model prediction."""
        try:
            # Process text to features using CLIP
            inputs = self.processor(
                text=text,
                return_tensors="pt",
                padding="max_length",
                truncation=True,
                max_length=77,
            )

            with torch.no_grad():
                text_features = self.clip_model.get_text_features(
                    inputs["input_ids"], inputs["attention_mask"]
                )
                # Convert to numpy for ONNX
                features_np = text_features.cpu().numpy()

            # ONNX inference
            input_name = self.onnx_session.get_inputs()[0].name
            result = self.onnx_session.run(None, {input_name: features_np})

            logits = result[0][0]  # First batch, all logits

            # Convert to probabilities
            import numpy as np

            exp_logits = np.exp(logits - np.max(logits))  # Numerical stability
            probs = exp_logits / np.sum(exp_logits)

            pred_class = np.argmax(logits)
            confidence = float(probs[pred_class])

            category = self.label_map.get(pred_class, "Unknown")
            return category, confidence

        except Exception as e:
            logger.error(f"ONNX prediction error: {e}")
            raise

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the currently loaded model."""
        return {
            "model_type": "ONNX" if self.use_onnx else "PyTorch",
            "device": str(self.device),
            "pytorch_model": (self.pytorch_model_path if not self.use_onnx else None),
            "onnx_model": self.onnx_model_path if self.use_onnx else None,
            "hardware_accelerated": self.device.type == "cuda",
        }
