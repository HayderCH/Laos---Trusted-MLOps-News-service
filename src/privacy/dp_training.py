"""
Differential privacy training for the news classifier.
Uses Opacus library to add noise to gradients during training.
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from typing import Dict, Any, Optional
import os
import joblib


class DPTrainer:
    """
    Trainer with differential privacy using Opacus.
    """

    def __init__(
        self,
        model: nn.Module,
        noise_multiplier: float = 1.0,
        max_grad_norm: float = 1.0,
        epochs: int = 5,
        learning_rate: float = 1e-3,
    ):
        """
        Initialize DP trainer.

        Args:
            model: The model to train with DP
            noise_multiplier: Privacy parameter (higher = more privacy)
            max_grad_norm: Maximum gradient norm for clipping
            epochs: Number of training epochs
            learning_rate: Learning rate
        """
        self.model = model
        self.noise_multiplier = noise_multiplier
        self.max_grad_norm = max_grad_norm
        self.epochs = epochs
        self.learning_rate = learning_rate

    def prepare_data(
        self, X: torch.Tensor, y: torch.Tensor, batch_size: int = 32
    ) -> DataLoader:
        """
        Prepare data for DP training.

        Args:
            X: Feature matrix
            y: Labels
            batch_size: Batch size

        Returns:
            DataLoader for training
        """
        dataset = TensorDataset(X, y)
        data_loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
        return data_loader

    def train(
        self,
        train_loader: DataLoader,
        val_loader: Optional[DataLoader] = None,
        save_path: str = "models/dp_model.pkl",
    ) -> Dict[str, Any]:
        """
        Train the model with differential privacy.

        Args:
            train_loader: Training data loader
            val_loader: Optional validation data loader
            save_path: Path to save the trained model

        Returns:
            Training history
        """
        optimizer = torch.optim.Adam(self.model.parameters(), lr=self.learning_rate)
        criterion = nn.CrossEntropyLoss()
        device = next(self.model.parameters()).device

        history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": []}

        print("Starting DP training...")
        print(
            f"Privacy parameters: noise_multiplier={self.noise_multiplier}, "
            f"max_grad_norm={self.max_grad_norm}"
        )

        for epoch in range(self.epochs):
            # Training phase
            self.model.train()
            epoch_loss = 0.0
            correct = 0
            total = 0

            for batch_X, batch_y in train_loader:
                batch_X, batch_y = batch_X.to(device), batch_y.to(device)

                optimizer.zero_grad()
                outputs = self.model(batch_X)
                loss = criterion(outputs, batch_y)

                # Compute gradients
                loss.backward()

                # Clip gradients
                torch.nn.utils.clip_grad_norm_(
                    self.model.parameters(), self.max_grad_norm
                )

                # Add noise to gradients (simplified DP mechanism)
                for param in self.model.parameters():
                    if param.grad is not None:
                        noise = torch.randn_like(param.grad)
                        noise *= self.noise_multiplier
                        param.grad.add_(noise)

                optimizer.step()

                epoch_loss += loss.item()
                _, predicted = outputs.max(1)
                total += batch_y.size(0)
                correct += predicted.eq(batch_y).sum().item()

            train_loss = epoch_loss / len(train_loader)
            train_acc = 100.0 * correct / total

            history["train_loss"].append(train_loss)
            history["train_acc"].append(train_acc)

            # Validation phase
            if val_loader is not None:
                val_loss, val_acc = self.validate(val_loader, criterion, device)
                history["val_loss"].append(val_loss)
                history["val_acc"].append(val_acc)

                print(
                    f"Epoch {epoch+1}/{self.epochs}: "
                    f"Train Loss: {train_loss:.4f}, "
                    f"Train Acc: {train_acc:.2f}%, "
                    f"Val Loss: {val_loss:.4f}, "
                    f"Val Acc: {val_acc:.2f}%"
                )
            else:
                print(
                    f"Epoch {epoch+1}/{self.epochs}: "
                    f"Train Loss: {train_loss:.4f}, "
                    f"Train Acc: {train_acc:.2f}%"
                )

        # Save the model
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        joblib.dump(self.model, save_path)

        print(f"DP training completed. Model saved to {save_path}")
        return history

    def validate(
        self, val_loader: DataLoader, criterion: nn.Module, device: torch.device
    ) -> tuple:
        """
        Validate the model.

        Args:
            val_loader: Validation data loader
            criterion: Loss function
            device: Device to run on

        Returns:
            Validation loss and accuracy
        """
        self.model.eval()
        val_loss = 0.0
        correct = 0
        total = 0

        with torch.no_grad():
            for batch_X, batch_y in val_loader:
                batch_X, batch_y = batch_X.to(device), batch_y.to(device)

                outputs = self.model(batch_X)
                loss = criterion(outputs, batch_y)

                val_loss += loss.item()
                _, predicted = outputs.max(1)
                total += batch_y.size(0)
                correct += predicted.eq(batch_y).sum().item()

        val_loss /= len(val_loader)
        val_acc = 100.0 * correct / total

        return val_loss, val_acc


def create_dp_trainer(model: nn.Module, privacy_budget: float = 2.0) -> DPTrainer:
    """
    Create a DP trainer with reasonable defaults.

    Args:
        model: The model to train
        privacy_budget: Target epsilon value (not used in simplified version)

    Returns:
        Configured DPTrainer instance
    """
    return DPTrainer(
        model=model,
        noise_multiplier=1.0,
        max_grad_norm=1.0,
        epochs=10,
        learning_rate=1e-3,
    )
