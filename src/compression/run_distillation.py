"""
Run knowledge distillation for model compression.

Distills knowledge from baseline model (teacher) to a smaller student model
for efficient inference while maintaining accuracy.
"""

import sys
import os
import torch
import joblib
import json
from transformers import CLIPProcessor, CLIPModel

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from src.compression.distillation import (
    create_distillation_trainer,
    create_student_model,
)
from src.data.clean import load_cleaned_data


def main():
    # Configuration
    TEACHER_MODEL_FILE = "models/baseline_model.pkl"
    STUDENT_MODEL_FILE = "models/distilled_model.pkl"
    CLIP_MODEL_NAME = "openai/clip-vit-base-patch32"
    METRICS_FILE = "metrics/distillation_history.json"

    # Load data and filter for AG News
    print("Loading cleaned data...")
    data = load_cleaned_data()

    # Filter for AG News articles only
    ag_news_data = [item for item in data if item["source"].startswith("AG News - ")]
    print(f"Found {len(ag_news_data)} AG News articles for distillation")

    texts = [item["title"] + " " + item["content"] for item in ag_news_data]
    labels = []
    for item in ag_news_data:
        label_str = item["source"].split(" - ")[1]
        labels.append(int(label_str))

    # Load CLIP processor
    processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)

    # Move models to device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Process texts to features using CLIP
    print("Processing texts to features...")
    inputs = processor(
        text=texts,
        return_tensors="pt",
        padding="max_length",
        truncation=True,
        max_length=77,
    )

    # Extract CLIP text features
    clip_model = CLIPModel.from_pretrained(CLIP_MODEL_NAME)
    clip_model.to(device)
    clip_model.eval()

    with torch.no_grad():
        text_features = clip_model.get_text_features(
            inputs["input_ids"].to(device), inputs["attention_mask"].to(device)
        )

    # Load teacher model
    print("Loading teacher model...")
    teacher_model = joblib.load(TEACHER_MODEL_FILE)

    # Create student model (smaller architecture)
    print("Creating student model...")
    student_model = create_student_model(
        input_dim=512,  # CLIP projection dimension
        hidden_dim=128,  # Smaller than teacher
        num_classes=4,
    )

    # Move models to device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    teacher_model.to(device)
    student_model.to(device)

    # Create distillation trainer
    distillation_trainer = create_distillation_trainer(
        teacher_model=teacher_model,
        student_model=student_model,
        temperature=2.0,  # Soften probability distributions
        alpha=0.5,  # Balance between distillation and hard target loss
    )

    # Prepare data
    X = text_features  # Use CLIP text features
    y = torch.tensor(labels, dtype=torch.long)
    train_loader = distillation_trainer.prepare_data(X, y, batch_size=32)

    # Train with distillation
    print("Starting knowledge distillation...")
    history = distillation_trainer.train(
        train_loader=train_loader, save_path=STUDENT_MODEL_FILE
    )

    # Save training history
    os.makedirs(os.path.dirname(METRICS_FILE), exist_ok=True)
    with open(METRICS_FILE, "w") as f:
        json.dump(history, f, indent=2)

    print("Distillation completed!")
    print(f"Student model saved to {STUDENT_MODEL_FILE}")
    print(f"Training history saved to {METRICS_FILE}")

    # Print final metrics
    print(".2f")


if __name__ == "__main__":
    main()
