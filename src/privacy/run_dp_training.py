"""
Run differential privacy training for the news classifier.
"""

import sys
import os
import torch
import joblib
import json
from transformers import CLIPProcessor

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from src.privacy.dp_training import create_dp_trainer
from src.data.clean import load_cleaned_data


def main():
    # Configuration
    MODEL_FILE = "models/baseline_model.pkl"
    CLIP_MODEL_NAME = "openai/clip-vit-base-patch32"
    DP_MODEL_FILE = "models/dp_model.pkl"

    # Load data and filter for AG News
    print("Loading cleaned data...")
    data = load_cleaned_data()

    # Filter for AG News articles only
    ag_news_data = [item for item in data if item["source"].startswith("AG News - ")]
    print(f"Found {len(ag_news_data)} AG News articles for DP training")

    texts = [item["title"] + " " + item["content"] for item in ag_news_data]
    labels = []
    for item in ag_news_data:
        label_str = item["source"].split(" - ")[1]
        labels.append(int(label_str))

    # Load CLIP processor
    processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)

    # Load CLIP model for feature extraction
    from transformers import CLIPModel

    clip_model = CLIPModel.from_pretrained(CLIP_MODEL_NAME)
    clip_model.eval()

    # Process texts to features
    print("Processing texts to features...")
    with torch.no_grad():
        inputs = processor(
            text=texts,
            return_tensors="pt",
            padding="max_length",
            truncation=True,
            max_length=77,
        )
        text_features = clip_model.get_text_features(
            inputs["input_ids"], inputs["attention_mask"]
        )

    # Load original model
    print("Loading original model...")
    original_model = joblib.load(MODEL_FILE)

    # Create DP trainer
    dp_trainer = create_dp_trainer(original_model, privacy_budget=2.0)

    # Prepare data
    X = text_features  # Use CLIP text features
    y = torch.tensor(labels, dtype=torch.long)
    train_loader = dp_trainer.prepare_data(X, y, batch_size=32)

    # Train with DP
    print("Starting DP training...")
    history = dp_trainer.train(train_loader, save_path=DP_MODEL_FILE)

    # Save training history
    with open("metrics/dp_training_history.json", "w") as f:
        json.dump(history, f, indent=2)

    print("DP training completed!")
    print(f"Model saved to {DP_MODEL_FILE}")
    print("Training history saved to metrics/dp_training_history.json")


if __name__ == "__main__":
    main()
