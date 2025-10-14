from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import torch
from transformers import CLIPProcessor, CLIPModel
import joblib

app = FastAPI(title="Trusted News Service",
              description="Multimodal news classifier API")

# Configuration
MODEL_FILE = "models/baseline_model.pkl"
CLIP_MODEL_NAME = "openai/clip-vit-base-patch32"

# Global variables for model
clip_model = None
classifier = None
processor = None


class NewsInput(BaseModel):
    title: str
    content: str
    image_url: Optional[str] = None  # Optional for future multimodal


class PredictionResponse(BaseModel):
    category: str
    confidence: float


LABEL_MAP = {
    0: "World",
    1: "Sports",
    2: "Business",
    3: "Sci/Tech"
}


@app.on_event("startup")
async def load_model():
    global clip_model, classifier, processor
    try:
        clip_model = CLIPModel.from_pretrained(CLIP_MODEL_NAME)
        classifier = joblib.load(MODEL_FILE)
        processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        clip_model.to(device)
        classifier.to(device)
        clip_model.eval()
        classifier.eval()
        print("Model loaded successfully")
    except Exception as e:
        print(f"Error loading model: {e}")
        raise


@app.post("/predict", response_model=PredictionResponse)
async def predict_news(input_data: NewsInput):
    try:
        text = input_data.title + " " + input_data.content

        # Process text
        inputs = processor(
            text=text,
            return_tensors="pt",
            padding="max_length",
            truncation=True,
            max_length=77
        )

        device = next(clip_model.parameters()).device
        input_ids = inputs["input_ids"].to(device)
        attention_mask = inputs["attention_mask"].to(device)

        with torch.no_grad():
            text_features = clip_model.get_text_features(
                input_ids, attention_mask)
            logits = classifier(text_features)
            probs = torch.softmax(logits, dim=1)
            pred_class = torch.argmax(logits, dim=1).item()
            confidence = probs[0][pred_class].item()

        category = LABEL_MAP.get(pred_class, "Unknown")

        return PredictionResponse(category=category, confidence=confidence)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
