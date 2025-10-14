"""
Uncertainty sampling for active learning.
"""

import torch
import numpy as np
from typing import List, Tuple


def calculate_uncertainty(probs: torch.Tensor) -> torch.Tensor:
    """
    Calculate uncertainty using entropy for multi-class classification.

    Args:
        probs: Probability distribution over classes (batch_size, num_classes)

    Returns:
        Uncertainty scores (batch_size,)
    """
    # Entropy: -sum(p * log(p))
    entropy = -torch.sum(probs * torch.log(probs + 1e-10), dim=1)
    return entropy


def select_uncertain_samples(
    clip_model,
    classifier,
    processor,
    texts: List[str],
    n_samples: int = 10
) -> Tuple[List[str], List[float]]:
    """
    Select most uncertain samples for labeling.

    Args:
        model: Trained classifier model
        processor: CLIP processor
        texts: List of unlabeled text samples
        n_samples: Number of samples to select

    Returns:
        Selected texts and their uncertainty scores
    """
    clip_model.eval()
    classifier.eval()
    device = next(classifier.parameters()).device

    uncertainties = []

    # Process in batches to avoid memory issues
    batch_size = 32
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i + batch_size]

        # Process text
        inputs = processor(
            text=batch_texts,
            return_tensors="pt",
            padding="max_length",
            truncation=True,
            max_length=77
        )

        input_ids = inputs["input_ids"].to(device)
        attention_mask = inputs["attention_mask"].to(device)

        with torch.no_grad():
            # Get CLIP text features
            text_features = clip_model.get_text_features(
                input_ids, attention_mask)

            # Get classifier predictions
            logits = classifier(text_features)
            probs = torch.softmax(logits, dim=1)

            # Calculate uncertainty
            batch_uncertainties = calculate_uncertainty(probs)
            uncertainties.extend(batch_uncertainties.cpu().numpy())

    # Select top n most uncertain samples
    uncertainties = np.array(uncertainties)
    top_indices = np.argsort(uncertainties)[-n_samples:]

    selected_texts = [texts[i] for i in top_indices]
    selected_uncertainties = uncertainties[top_indices].tolist()

    return selected_texts, selected_uncertainties


def simulate_unlabeled_data(n_samples: int = 1000) -> List[str]:
    """
    Simulate unlabeled news data for active learning demonstration.
    In practice, this would come from your data collection pipeline.

    Args:
        n_samples: Number of simulated samples

    Returns:
        List of simulated news texts
    """
    # Simple simulation - in real scenario, use actual unlabeled data
    templates = [
        "Breaking news: {} announces major development in {}",
        "Market update: {} shares rise after {}",
        "Sports: {} defeats {} in thrilling match",
        "Technology: New {} breakthrough promises to {}",
        "Business: {} reports record profits from {}",
    ]

    subjects = ["Company", "Team", "Researcher", "Government", "Startup"]
    objects = ["AI", "market", "competition", "innovation", "growth"]

    simulated_texts = []
    for _ in range(n_samples):
        template = np.random.choice(templates)
        subject = np.random.choice(subjects)
        obj = np.random.choice(objects)
        text = template.format(subject, obj)
        simulated_texts.append(text)

    return simulated_texts