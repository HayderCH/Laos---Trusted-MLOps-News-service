"""
Run active learning pipeline to select uncertain samples for labeling.
"""

import os
import sys
import json
import torch
import joblib
from transformers import CLIPProcessor, CLIPModel

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from src.active_learning.uncertainty_sampling import (
    select_uncertain_samples,
    simulate_unlabeled_data,
)


def main():
    # Configuration
    MODEL_FILE = "models/baseline_model.pkl"
    CLIP_MODEL_NAME = "openai/clip-vit-base-patch32"

    # Load models
    print("Loading models...")
    clip_model = CLIPModel.from_pretrained(CLIP_MODEL_NAME)
    classifier = joblib.load(MODEL_FILE)
    processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    clip_model.to(device)
    classifier.to(device)
    clip_model.eval()
    classifier.eval()

    # Simulate unlabeled data (in practice, use real unlabeled data)
    print("Generating simulated unlabeled data...")
    unlabeled_texts = simulate_unlabeled_data(n_samples=1000)

    # Select uncertain samples
    print("Selecting uncertain samples...")
    uncertain_texts, uncertainties = select_uncertain_samples(
        clip_model, classifier, processor, unlabeled_texts, n_samples=50
    )

    # Save results
    results = {
        "selected_samples": uncertain_texts,
        "uncertainties": uncertainties,
        "total_unlabeled": len(unlabeled_texts),
    }

    os.makedirs("active_learning_results", exist_ok=True)
    with open("active_learning_results/uncertain_samples.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"Selected {len(uncertain_texts)} uncertain samples")
    print("Results saved to active_learning_results/uncertain_samples.json")

    # Print top 5 most uncertain samples
    print("\nTop 5 most uncertain samples:")
    for i, (text, uncertainty) in enumerate(
        zip(uncertain_texts[-5:], uncertainties[-5:])
    ):
        print(".3f")


if __name__ == "__main__":
    main()
