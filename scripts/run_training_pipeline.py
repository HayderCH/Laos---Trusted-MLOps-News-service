#!/usr/bin/env python3
"""
Quick Training Pipeline for Trusted News Service

This script runs the complete pipeline:
1. Data ingestion from RSS feeds and datasets
2. Data cleaning and preprocessing
3. Model training with MLflow tracking
4. Model evaluation and metrics
"""

import os
import sys
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def run_data_ingestion():
    """Run data ingestion from RSS feeds and datasets."""
    print("📊 Starting data ingestion...")

    try:
        from data.ingestion import (
            fetch_rss_articles,
            fetch_open_dataset_articles,
            save_articles,
        )

        # Fetch articles from RSS feeds
        rss_articles = fetch_rss_articles(max_articles=100)
        print(f"✅ Fetched {len(rss_articles)} articles from RSS feeds")

        # Fetch labeled articles from AG News dataset
        ag_articles = fetch_open_dataset_articles(max_articles=500)
        print(f"✅ Fetched {len(ag_articles)} labeled articles from AG News")

        # Combine all articles
        all_articles = rss_articles + ag_articles
        print(f"📊 Total articles collected: {len(all_articles)}")

        # Save raw data
        save_articles(all_articles, "articles.json")
        print("✅ Saved all articles to data/raw/articles.json")

        return True
    except Exception as e:
        print(f"❌ Data ingestion failed: {e}")
        return False


def run_data_cleaning():
    """Run data cleaning and preprocessing."""
    print("🧹 Starting data cleaning...")

    try:
        from data.clean import clean_articles

        # Clean the articles
        input_file = "data/raw/articles.json"
        output_file = "data/processed/cleaned_articles.json"

        if os.path.exists(input_file):
            clean_articles(input_file, output_file)
            print("✅ Data cleaning completed")
            return True
        else:
            print(f"⚠️ Input file {input_file} not found, skipping cleaning")
            return False

    except Exception as e:
        print(f"❌ Data cleaning failed: {e}")
        return False


def run_model_training():
    """Run model training with MLflow tracking."""
    print("🤖 Starting model training...")

    try:
        # Import and run training
        from models.train import main as train_main

        # Run training
        train_main()
        print("✅ Model training completed")
        return True

    except Exception as e:
        print(f"❌ Model training failed: {e}")
        return False


def run_model_evaluation():
    """Run model evaluation and generate metrics."""
    print("📈 Starting model evaluation...")

    try:
        from models.evaluate import evaluate_model

        # Run evaluation
        results = evaluate_model()
        print("✅ Model evaluation completed")

        # Save results
        with open("metrics/evaluation_results.json", "w") as f:
            json.dump(results, f, indent=2)

        return True
    except Exception as e:
        print(f"❌ Model evaluation failed: {e}")
        return False


def main():
    """Run the complete training pipeline."""
    print("🚀 Starting Trusted News Service Training Pipeline")
    print("=" * 60)

    # Create necessary directories
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)
    os.makedirs("models", exist_ok=True)
    os.makedirs("metrics", exist_ok=True)

    pipeline_steps = [
        ("Data Ingestion", run_data_ingestion),
        ("Data Cleaning", run_data_cleaning),
        ("Model Training", run_model_training),
        ("Model Evaluation", run_model_evaluation),
    ]

    completed_steps = 0
    total_steps = len(pipeline_steps)

    for step_name, step_func in pipeline_steps:
        print(f"\n🔄 Step {completed_steps + 1}/{total_steps}: {step_name}")
        if step_func():
            completed_steps += 1
            print(f"✅ {step_name} completed successfully")
        else:
            print(f"❌ {step_name} failed")
            break

    print("\n" + "=" * 60)
    if completed_steps == total_steps:
        print("🎉 Training pipeline completed successfully!")
        print(f"✅ {completed_steps}/{total_steps} steps completed")

        # Print summary
        print("\n📊 Pipeline Summary:")
        print("- Data collected and processed")
        print("- Model trained with MLflow tracking")
        print("- Evaluation metrics generated")
        print("- Artifacts saved to respective directories")

        print("\n📁 Check these directories for outputs:")
        print("- data/raw/: Raw collected data")
        print("- data/processed/: Cleaned data")
        print("- models/: Trained model artifacts")
        print("- metrics/: Evaluation results")
        print("- mlruns/: MLflow experiment tracking")

    else:
        print(
            f"⚠️ Training pipeline partially completed: {completed_steps}/{total_steps} steps"
        )
        print("Check the error messages above for details")

    return completed_steps == total_steps


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
