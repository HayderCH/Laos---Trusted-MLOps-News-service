#!/usr/bin/env python3
"""
Version Manager for Multi-Version Model Serving.

Manages multiple model versions with automatic loading and switching.
"""

import os
from typing import Dict, Any, Optional
from .model_manager import ModelManager
import logging

logger = logging.getLogger(__name__)


class VersionManager:
    """
    Manages multiple model versions for A/B testing and canary deployments.

    Supports loading different model versions and switching between them.
    """

    def __init__(self, models_dir: str = "models"):
        self.models_dir = models_dir
        self.versions: Dict[str, ModelManager] = {}
        self.active_versions: Dict[str, bool] = {}

        # Ensure models directory exists
        os.makedirs(models_dir, exist_ok=True)

    def register_version(self, version_id: str, model_path: str) -> bool:
        """
        Register a new model version.

        Args:
            version_id: Unique identifier for the version
            model_path: Path to the model file

        Returns:
            True if registration successful
        """
        try:
            # Create model manager for this version
            model_manager = ModelManager(
                pytorch_model_path=model_path,
                onnx_model_path=model_path.replace(".pkl", ".onnx"),
            )

            # Load the model
            success = model_manager.load_models()
            if success:
                self.versions[version_id] = model_manager
                self.active_versions[version_id] = True

                logger.info(
                    "Registered version %s with model %s", version_id, model_path
                )
                return True
            else:
                logger.error("Failed to load model for version %s", version_id)
                return False

        except Exception as e:
            logger.error("Error registering version %s: %s", version_id, str(e))
            return False

    def unregister_version(self, version_id: str) -> bool:
        """
        Unregister a model version.

        Args:
            version_id: Version to unregister

        Returns:
            True if successful
        """
        if version_id in self.versions:
            del self.versions[version_id]
            del self.active_versions[version_id]
            logger.info("Unregistered version %s", version_id)
            return True

        return False

    def get_version(self, version_id: str) -> Optional[ModelManager]:
        """
        Get model manager for a specific version.

        Args:
            version_id: Version identifier

        Returns:
            ModelManager instance or None if not found
        """
        return self.versions.get(version_id)

    def predict_with_version(
        self, version_id: str, text: str
    ) -> Optional[Dict[str, Any]]:
        """
        Make prediction using a specific model version.

        Args:
            version_id: Version to use for prediction
            text: Input text to classify

        Returns:
            Prediction result or None if version not available
        """
        model_manager = self.get_version(version_id)
        if model_manager and self.active_versions.get(version_id, False):
            try:
                category, confidence = model_manager.predict(text)
                return {
                    "category": category,
                    "confidence": confidence,
                    "version": version_id,
                    "model_info": model_manager.get_model_info(),
                }
            except Exception as e:
                logger.error("Prediction failed for version %s: %s", version_id, str(e))
                return None

        return None

    def list_versions(self) -> Dict[str, Dict[str, Any]]:
        """
        List all registered versions with their status.

        Returns:
            Dictionary of version information
        """
        versions_info = {}

        for version_id, model_manager in self.versions.items():
            model_info = model_manager.get_model_info()
            versions_info[version_id] = {
                "active": self.active_versions.get(version_id, False),
                "model_type": model_info.get("model_type", "unknown"),
                "device": model_info.get("device", "unknown"),
                "hardware_accelerated": model_info.get("hardware_accelerated", False),
            }

        return versions_info

    def activate_version(self, version_id: str) -> bool:
        """
        Activate a registered version.

        Args:
            version_id: Version to activate

        Returns:
            True if successful
        """
        if version_id in self.versions:
            self.active_versions[version_id] = True
            logger.info("Activated version %s", version_id)
            return True
        return False

    def deactivate_version(self, version_id: str) -> bool:
        """
        Deactivate a version.

        Args:
            version_id: Version to deactivate

        Returns:
            True if successful
        """
        if version_id in self.active_versions:
            self.active_versions[version_id] = False
            logger.info("Deactivated version %s", version_id)
            return True
        return False

    def get_active_versions(self) -> list:
        """
        Get list of currently active versions.

        Returns:
            List of active version IDs
        """
        return [vid for vid, active in self.active_versions.items() if active]

    def cleanup(self):
        """Clean up resources."""
        self.versions.clear()
        self.active_versions.clear()
        logger.info("Version manager cleaned up")


# Global version manager instance
# Global version manager instance
version_manager = VersionManager()
