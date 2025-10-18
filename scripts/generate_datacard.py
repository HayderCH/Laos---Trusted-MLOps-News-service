#!/usr/bin/env python3
"""
DataCard Generation Script for Trusted News Service

This script automatically generates a DataCard for the news classification dataset
following the DataCards standard (https://datacards.github.io/).
"""

import json
from datetime import datetime
from pathlib import Path
import pandas as pd
from typing import Dict, Any


class DataCardGenerator:
    """Generates DataCards for ML datasets following the DataCards standard."""

    def __init__(self, data_path: str = "data/processed"):
        self.data_path = Path(data_path)
        self.project_root = Path(__file__).parent.parent
        self.datacard = {
            "name": "Trusted News Classification Dataset",
            "description": "A curated dataset for news article classification with trust and bias analysis",
            "url": "",
            "version": "1.0.0",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "licence": "MIT",
            "creators": ["Trusted News Service Team"],
            "contact": "trusted-news-service@example.com",
            "ethics": {
                "risks": [
                    "Potential for biased classification affecting news credibility assessment",
                    "Privacy concerns with news source attribution",
                    "Misuse for automated censorship or content filtering",
                ],
                "recommendations": [
                    "Regular bias audits and dataset updates",
                    "Transparent model decision explanations",
                    "Human oversight for high-stakes decisions",
                ],
            },
            "dataset": {},
            "model": {},
            "metrics": {},
            "considerations": {},
        }

    def analyze_dataset(self) -> Dict[str, Any]:
        """Analyze the dataset structure and generate dataset metadata."""
        dataset_info = {
            "type": "tabular",
            "format": "parquet/csv",
            "size": {},
            "features": [],
            "instances": 0,
            "splits": [],
        }

        try:
            # Look for processed data files
            processed_dir = self.data_path
            if processed_dir.exists():
                files = list(processed_dir.glob("*.parquet")) + list(
                    processed_dir.glob("*.csv")
                )

                for file_path in files:
                    if file_path.suffix == ".parquet":
                        df = pd.read_parquet(file_path)
                    elif file_path.suffix == ".csv":
                        df = pd.read_csv(file_path)

                    dataset_info["instances"] += len(df)
                    dataset_info["size"]["rows"] = len(df)
                    dataset_info["size"]["columns"] = len(df.columns)

                    # Analyze features
                    for col in df.columns:
                        feature_info = {
                            "name": col,
                            "type": str(df[col].dtype),
                            "description": self._infer_feature_description(col),
                            "statistics": self._compute_feature_stats(df[col]),
                        }
                        dataset_info["features"].append(feature_info)

                    # Detect data splits
                    if "split" in df.columns:
                        splits = df["split"].value_counts().to_dict()
                        dataset_info["splits"] = [
                            {"name": k, "size": v} for k, v in splits.items()
                        ]

        except Exception as e:
            print(f"Warning: Could not analyze dataset: {e}")
            # Provide default structure
            dataset_info["features"] = [
                {
                    "name": "title",
                    "type": "string",
                    "description": "News article title",
                    "statistics": {"unique_values": 0, "missing_values": 0},
                },
                {
                    "name": "content",
                    "type": "string",
                    "description": "News article content",
                    "statistics": {"unique_values": 0, "missing_values": 0},
                },
                {
                    "name": "label",
                    "type": "categorical",
                    "description": "Trust classification label",
                    "statistics": {"unique_values": 0, "missing_values": 0},
                },
            ]

        return dataset_info

    def _infer_feature_description(self, column_name: str) -> str:
        """Infer feature description based on column name."""
        descriptions = {
            "title": "News article headline or title",
            "content": "Full text content of the news article",
            "text": "Combined title and content text",
            "label": "Classification label (trustworthy/untrustworthy)",
            "source": "News source or publisher",
            "date": "Publication date",
            "url": "Article URL",
            "category": "News category or topic",
            "bias_score": "Political bias score",
            "credibility_score": "Source credibility rating",
            "split": "Dataset split (train/validation/test)",
        }
        return descriptions.get(column_name.lower(), f"Feature: {column_name}")

    def _compute_feature_stats(self, series: pd.Series) -> Dict[str, Any]:
        """Compute basic statistics for a feature."""
        stats = {
            "missing_values": series.isnull().sum(),
            "missing_percentage": round(series.isnull().sum() / len(series) * 100, 2),
        }

        if series.dtype == "object":
            stats["unique_values"] = series.nunique()
            if series.nunique() < 20:  # For categorical features
                stats["value_counts"] = series.value_counts().to_dict()
        elif series.dtype in ["int64", "float64"]:
            stats.update(
                {
                    "mean": round(series.mean(), 2) if not series.empty else None,
                    "std": round(series.std(), 2) if not series.empty else None,
                    "min": series.min() if not series.empty else None,
                    "max": series.max() if not series.empty else None,
                }
            )

        return stats

    def generate_datacard(self) -> Dict[str, Any]:
        """Generate the complete DataCard."""
        # Analyze dataset
        dataset_info = self.analyze_dataset()
        self.datacard["dataset"] = dataset_info

        # Add model considerations
        self.datacard["model"] = {
            "intended_use": "News article credibility classification",
            "limitations": [
                "May not generalize to non-English content",
                "Performance may degrade on highly specialized topics",
                "Cannot detect sarcasm or nuanced misinformation",
            ],
            "tradeoffs": [
                "Higher precision may reduce recall on edge cases",
                "Model size vs inference speed tradeoffs",
                "Privacy-preserving techniques may impact accuracy",
            ],
        }

        # Add metrics considerations
        self.datacard["metrics"] = {
            "primary": ["macro_f1", "precision", "recall"],
            "fairness": ["demographic_parity", "equal_opportunity"],
            "robustness": ["adversarial_accuracy", "distribution_shift_resistance"],
        }

        # Add additional considerations
        self.datacard["considerations"] = {
            "data_collection": {
                "process": "Aggregated from multiple news sources with credibility ratings",
                "labeling": "Expert annotation with inter-rater agreement validation",
                "sampling": "Stratified sampling to ensure topic and source diversity",
            },
            "data_preprocessing": {
                "cleaning": "Removed duplicates, standardized text encoding",
                "normalization": "Lowercasing, punctuation removal, stopword filtering",
                "augmentation": "None applied to maintain authenticity",
            },
            "bias_analysis": {
                "potential_biases": [
                    "Source representation bias",
                    "Topic coverage bias",
                    "Temporal bias in news patterns",
                ],
                "mitigation": [
                    "Balanced source representation",
                    "Regular bias audits",
                    "Adversarial training techniques",
                ],
            },
        }

        return self.datacard

    def save_datacard(self, output_path: str = "docs/datacard.json"):
        """Save the DataCard to a JSON file."""
        datacard = self.generate_datacard()

        output_file = self.project_root / output_path
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(datacard, f, indent=2, ensure_ascii=False)

        print(f"DataCard saved to {output_file}")
        return str(output_file)


def main():
    """Main entry point for DataCard generation."""
    generator = DataCardGenerator()
    output_path = generator.save_datacard()

    print("DataCard generation completed!")
    print(f"Output: {output_path}")

    # Print summary
    datacard = generator.generate_datacard()
    print("\nDataset Summary:")
    print(f"- Instances: {datacard['dataset'].get('instances', 'Unknown')}")
    print(f"- Features: {len(datacard['dataset'].get('features', []))}")
    print(f"- Splits: {len(datacard['dataset'].get('splits', []))}")


if __name__ == "__main__":
    main()
