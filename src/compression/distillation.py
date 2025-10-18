"""
Knowledge distillation implementation for model compression.

Implements distillation from teacher (baseline) to student (smaller) model
using soft targets and temperature scaling.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset
from typing import Dict, Any, Optional, Tuple
import os
import joblib


class DistillationTrainer:
    """
    Knowledge distillation trainer for compressing models.

    Distills knowledge from a large teacher model to a smaller student model
    using soft targets with temperature scaling.
    """

    def __init__(
        self,
        teacher_model: nn.Module,
        student_model: nn.Module,
        temperature: float = 2.0,
        alpha: float = 0.5,
        learning_rate: float = 1e-3,
        epochs: int = 10,
    ):
        """
        Initialize distillation trainer.

        Args:
            teacher_model: Pre-trained teacher model
            student_model: Student model to be trained
            temperature: Temperature for softening probability distributions
            alpha: Weight for distillation loss vs hard target loss
            learning_rate: Learning rate for student training
            epochs: Number of training epochs
        """
        self.teacher_model = teacher_model
        self.student_model = student_model
        self.temperature = temperature
        self.alpha = alpha
        self.learning_rate = learning_rate
        self.epochs = epochs

        # Set teacher to eval mode (no gradients needed)
        self.teacher_model.eval()
        for param in self.teacher_model.parameters():
            param.requires_grad = False

    def distillation_loss(
        self,
        student_logits: torch.Tensor,
        teacher_logits: torch.Tensor,
        hard_targets: torch.Tensor,
        temperature: float,
        alpha: float,
    ) -> torch.Tensor:
        """
        Compute distillation loss combining soft and hard targets.

        Args:
            student_logits: Raw logits from student model
            teacher_logits: Raw logits from teacher model
            hard_targets: Ground truth labels
            temperature: Temperature for softening
            alpha: Weight for distillation loss

        Returns:
            Combined distillation loss
        """
        # Soft targets from teacher
        teacher_soft = F.softmax(teacher_logits / temperature, dim=1)
        student_soft = F.log_softmax(student_logits / temperature, dim=1)

        # Distillation loss (KL divergence on soft targets)
        distillation_loss = F.kl_div(
            student_soft, teacher_soft, reduction="batchmean"
        ) * (temperature**2)

        # Hard target loss (cross-entropy)
        hard_loss = F.cross_entropy(student_logits, hard_targets)

        # Combined loss
        return alpha * distillation_loss + (1 - alpha) * hard_loss

    def prepare_data(
        self, X: torch.Tensor, y: torch.Tensor, batch_size: int = 32
    ) -> DataLoader:
        """
        Prepare data for distillation training.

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
        save_path: str = "models/distilled_model.pkl",
    ) -> Dict[str, Any]:
        """
        Train student model using knowledge distillation.

        Args:
            train_loader: Training data loader
            val_loader: Optional validation data loader
            save_path: Path to save the distilled model

        Returns:
            Training history
        """
        optimizer = torch.optim.Adam(
            self.student_model.parameters(), lr=self.learning_rate
        )

        device = next(self.student_model.parameters()).device
        self.teacher_model.to(device)

        history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": []}

        for epoch in range(self.epochs):
            # Training phase
            self.student_model.train()
            epoch_loss = 0.0
            correct = 0
            total = 0

            for batch_X, batch_y in train_loader:
                batch_X, batch_y = batch_X.to(device), batch_y.to(device)

                optimizer.zero_grad()

                # Get teacher predictions (no gradients)
                with torch.no_grad():
                    teacher_logits = self.teacher_model(batch_X)

                # Get student predictions
                student_logits = self.student_model(batch_X)

                # Compute distillation loss
                loss = self.distillation_loss(
                    student_logits,
                    teacher_logits,
                    batch_y,
                    self.temperature,
                    self.alpha,
                )

                loss.backward()
                optimizer.step()

                epoch_loss += loss.item()
                _, predicted = student_logits.max(1)
                total += batch_y.size(0)
                correct += predicted.eq(batch_y).sum().item()

            train_loss = epoch_loss / len(train_loader)
            train_acc = 100.0 * correct / total

            history["train_loss"].append(train_loss)
            history["train_acc"].append(train_acc)

            # Validation phase
            if val_loader is not None:
                val_loss, val_acc = self.validate(val_loader, device)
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

        # Save the distilled model
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        joblib.dump(self.student_model, save_path)

        print(f"Distillation completed. Model saved to {save_path}")
        return history

    def validate(
        self, val_loader: DataLoader, device: torch.device
    ) -> Tuple[float, float]:
        """
        Validate the student model.

        Args:
            val_loader: Validation data loader
            device: Device to run on

        Returns:
            Validation loss and accuracy
        """
        self.student_model.eval()
        val_loss = 0.0
        correct = 0
        total = 0
        criterion = nn.CrossEntropyLoss()

        with torch.no_grad():
            for batch_X, batch_y in val_loader:
                batch_X, batch_y = batch_X.to(device), batch_y.to(device)

                outputs = self.student_model(batch_X)
                loss = criterion(outputs, batch_y)

                val_loss += loss.item()
                _, predicted = outputs.max(1)
                total += batch_y.size(0)
                correct += predicted.eq(batch_y).sum().item()

        val_loss /= len(val_loader)
        val_acc = 100.0 * correct / total

        return val_loss, val_acc


def create_student_model(
    input_dim: int = 512, hidden_dim: int = 128, num_classes: int = 4
) -> nn.Module:
    """
    Create a smaller student model for distillation.

    Args:
        input_dim: Input feature dimension (CLIP projection dim)
        hidden_dim: Hidden layer dimension (smaller than teacher)
        num_classes: Number of output classes

    Returns:
        Student model with reduced capacity
    """
    return nn.Sequential(
        nn.Linear(input_dim, hidden_dim),
        nn.ReLU(),
        nn.Dropout(0.1),
        nn.Linear(hidden_dim, num_classes),
    )


def create_distillation_trainer(
    teacher_model: nn.Module,
    student_model: nn.Module,
    temperature: float = 2.0,
    alpha: float = 0.5,
) -> DistillationTrainer:
    """
    Create a distillation trainer with reasonable defaults.

    Args:
        teacher_model: Pre-trained teacher model
        student_model: Student model to be trained
        temperature: Temperature for softening
        alpha: Weight for distillation loss

    Returns:
        Configured DistillationTrainer instance
    """
    return DistillationTrainer(
        teacher_model=teacher_model,
        student_model=student_model,
        temperature=temperature,
        alpha=alpha,
        learning_rate=1e-3,
        epochs=15,
    )
