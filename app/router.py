from pathlib import Path
import joblib

MODEL_PATH = Path(__file__).resolve().parent.parent / "ml" / "model.joblib"
model = joblib.load(MODEL_PATH)

CHANNEL_ROUTES = {
    "urgent": ["sms", "push", "email"],
    "info": ["push", "email", "sms"],
    "promo": ["email", "push", "sms"]
}

DEFAULT_ROUTE = ["email", "sms", "push"]

def get_channel_order(message: str) -> tuple[str,list[str]]:
    category = model.predict([message])[0]
    channels = CHANNEL_ROUTES.get(category, DEFAULT_ROUTE)
    return category, channels