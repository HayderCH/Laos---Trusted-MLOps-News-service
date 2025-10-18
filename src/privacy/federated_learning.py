#!/usr/bin/env python3
"""
Federated Learning Trainer - Simulated Federated Learning
for Privacy Experiments
"""

import sys
import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
import joblib
import copy
from typing import List, Dict, Tuple
import json


class FederatedTrainer:
    """Simulated federated learning trainer."""

    def __init__(
        self,
        num_clients: int = 5,
        rounds: int = 10,
        local_epochs: int = 5,
        learning_rate: float = 1e-3,
        client_sample_fraction: float = 0.8,
    ):
        """
        Initialize federated learning trainer.

        Args:
            num_clients: Number of simulated clients
            rounds: Number of communication rounds
            local_epochs: Local training epochs per client per round
            learning_rate: Learning rate for local training
            client_sample_fraction: Fraction of clients to sample per round
        """
        self.num_clients = num_clients
        self.rounds = rounds
        self.local_epochs = local_epochs
        self.learning_rate = learning_rate
        self.client_sample_fraction = client_sample_fraction

        # Results tracking
        self.round_history = []

    def create_client_datasets(
        self, features: torch.Tensor, labels: torch.Tensor
    ) -> List[Tuple[torch.Tensor, torch.Tensor]]:
        """
        Split data into client datasets (non-IID distribution).

        Args:
            features: Feature tensor
            labels: Label tensor

        Returns:
            List of (client_features, client_labels) tuples
        """
        # Create non-IID distribution by sorting by labels and chunking
        sorted_indices = torch.argsort(labels)
        features_sorted = features[sorted_indices]
        labels_sorted = labels[sorted_indices]

        # Split into client datasets
        client_datasets = []
        samples_per_client = len(features) // self.num_clients

        for i in range(self.num_clients):
            start_idx = i * samples_per_client
            end_idx = (
                (i + 1) * samples_per_client
                if i < self.num_clients - 1
                else len(features)
            )

            client_features = features_sorted[start_idx:end_idx]
            client_labels = labels_sorted[start_idx:end_idx]

            client_datasets.append((client_features, client_labels))

        return client_datasets

    def train_client(
        self,
        client_model: nn.Module,
        client_features: torch.Tensor,
        client_labels: torch.Tensor,
    ) -> Dict[str, torch.Tensor]:
        """
        Train a client model locally.

        Args:
            client_model: Local model copy
            client_features: Client's feature data
            client_labels: Client's label data

        Returns:
            Dictionary with model parameters
        """
        # Create data loader
        dataset = TensorDataset(client_features, client_labels)
        dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

        # Set up optimizer and loss
        optimizer = optim.Adam(client_model.parameters(), lr=self.learning_rate)
        criterion = nn.CrossEntropyLoss()

        # Training loop
        client_model.train()
        for epoch in range(self.local_epochs):
            epoch_loss = 0.0
            correct = 0
            total = 0

            for batch_features, batch_labels in dataloader:
                optimizer.zero_grad()

                outputs = client_model(batch_features)
                loss = criterion(outputs, batch_labels)

                loss.backward()
                optimizer.step()

                epoch_loss += loss.item()
            _, predicted = outputs.max(1)
            total += batch_labels.size(0)
            correct += predicted.eq(batch_labels).sum().item()

        # Return model parameters
        return {
            name: param.clone() for name, param in client_model.state_dict().items()
        }

    def aggregate_models(
        self, client_params_list: List[Dict[str, torch.Tensor]]
    ) -> Dict[str, torch.Tensor]:
        """
        Aggregate client model parameters using FedAvg.

        Args:
            client_params_list: List of client parameter dictionaries

        Returns:
            Aggregated global model parameters
        """
        if not client_params_list:
            raise ValueError("No client parameters to aggregate")

        # Initialize aggregated parameters
        aggregated_params = {}
        num_clients = len(client_params_list)

        # Average parameters across clients
        for param_name in client_params_list[0].keys():
            param_sum = torch.zeros_like(client_params_list[0][param_name])

            for client_params in client_params_list:
                param_sum += client_params[param_name]

            aggregated_params[param_name] = param_sum / num_clients

        return aggregated_params

    def evaluate_model(
        self, model: nn.Module, features: torch.Tensor, labels: torch.Tensor
    ) -> Dict[str, float]:
        """
        Evaluate model performance.

        Args:
            model: Model to evaluate
            features: Test features
            labels: Test labels

        Returns:
            Dictionary with evaluation metrics
        """
        model.eval()
        criterion = nn.CrossEntropyLoss()

        with torch.no_grad():
            outputs = model(features)
            loss = criterion(outputs, labels)

            _, predicted = outputs.max(1)
            correct = predicted.eq(labels).sum().item()
            accuracy = 100.0 * correct / labels.size(0)

        return {"loss": loss.item(), "accuracy": accuracy}

    def train(
        self, global_model: nn.Module, features: torch.Tensor, labels: torch.Tensor
    ) -> Tuple[nn.Module, Dict]:
        """
        Run federated learning training.

        Args:
            global_model: Initial global model
            features: Training features
            labels: Training labels

        Returns:
            Tuple of (final_global_model, training_metrics)
        """
        print(f"Starting federated learning with {self.num_clients} clients")
        print(
            f"Training for {self.rounds} rounds, {self.local_epochs} local epochs per round"
        )

        # Create client datasets
        client_datasets = self.create_client_datasets(features, labels)

        # Initialize global model
        current_global_model = copy.deepcopy(global_model)

        # Training loop
        for round_num in range(self.rounds):
            print(f"\nRound {round_num + 1}/{self.rounds}")

            # Sample clients for this round
            num_clients_this_round = max(
                1, int(self.num_clients * self.client_sample_fraction)
            )
            selected_client_indices = np.random.choice(
                self.num_clients, size=num_clients_this_round, replace=False
            )

            print(
                f"Selected {num_clients_this_round} clients: {selected_client_indices.tolist()}"
            )

            # Train selected clients
            client_params_list = []
            round_metrics = []

            for client_idx in selected_client_indices:
                print(f"Training client {client_idx}...")

                # Create client model copy
                client_model = copy.deepcopy(current_global_model)

                # Get client data
                client_features, client_labels = client_datasets[client_idx]

                # Train client locally
                client_params = self.train_client(
                    client_model, client_features, client_labels
                )
                client_params_list.append(client_params)

                # Evaluate client model
                client_metrics = self.evaluate_model(
                    client_model, client_features, client_labels
                )
                round_metrics.append(client_metrics)

                print(".2f" ".4f")

            # Aggregate client updates
            aggregated_params = self.aggregate_models(client_params_list)

            # Update global model
            current_global_model.load_state_dict(aggregated_params)

            # Evaluate global model
            global_metrics = self.evaluate_model(current_global_model, features, labels)

            # Record round results
            round_result = {
                "round": round_num + 1,
                "selected_clients": selected_client_indices.tolist(),
                "num_clients": num_clients_this_round,
                "client_metrics": round_metrics,
                "global_accuracy": global_metrics["accuracy"],
                "global_loss": global_metrics["loss"],
            }

            self.round_history.append(round_result)

            print("Global model - Accuracy: .2f" "Loss: .4f")

        # Final evaluation
        final_metrics = self.evaluate_model(current_global_model, features, labels)

        training_summary = {
            "final_accuracy": final_metrics["accuracy"],
            "final_loss": final_metrics["loss"],
            "rounds": self.rounds,
            "total_clients": self.num_clients,
            "round_history": self.round_history,
        }

        return current_global_model, training_summary


def simulate_federated_learning():
    """Run a complete federated learning simulation."""
    print("🔗 FEDERATED LEARNING SIMULATION")
    print("=" * 50)

    # Load baseline model and data
    try:
        baseline_model = joblib.load("models/baseline_model.pkl")
        print("Loaded baseline model")
    except FileNotFoundError:
        print(
            "Error: baseline_model.pkl not found. Please run baseline training first."
        )
        return None

    # Load and prepare data
    sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))
    from src.data.clean import load_cleaned_data
    from transformers import CLIPProcessor, CLIPModel

    data = load_cleaned_data()
    ag_news_data = [item for item in data if item["source"].startswith("AG News - ")][
        :2000
    ]  # Use subset for faster simulation

    texts = [item["title"] + " " + item["content"] for item in ag_news_data]
    labels = [int(item["source"].split(" - ")[1]) for item in ag_news_data]

    # Extract features
    print("Extracting CLIP features...")
    processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
    clip_model.eval()

    with torch.no_grad():
        inputs = processor(
            text=texts,
            return_tensors="pt",
            padding="max_length",
            truncation=True,
            max_length=77,
        )
        features = clip_model.get_text_features(
            inputs["input_ids"], inputs["attention_mask"]
        )

    labels_tensor = torch.tensor(labels, dtype=torch.long)

    # Move features to same device as model
    device = next(baseline_model.parameters()).device
    features = features.to(device)
    labels_tensor = labels_tensor.to(device)

    # Run federated learning
    fed_trainer = FederatedTrainer(
        num_clients=5, rounds=5, local_epochs=3, learning_rate=1e-3
    )

    final_model, metrics = fed_trainer.train(baseline_model, features, labels_tensor)

    # Save results
    os.makedirs("federated_experiments", exist_ok=True)

    with open("federated_experiments/federated_results.json", "w") as f:
        json.dump(metrics, f, indent=2)

    joblib.dump(final_model, "models/federated_model.pkl")

    print("\n✅ Federated learning simulation completed!")
    print(".2f")
    print("Results saved to federated_experiments/federated_results.json")
    print("Model saved to models/federated_model.pkl")

    return metrics


if __name__ == "__main__":
    results = simulate_federated_learning()
