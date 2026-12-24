from pathlib import Path
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

# Small labeled dataset: (message_text, label)
TRAINING_DATA = [
    # --- urgent ---
    ("Your OTP is 482910. Do not share it with anyone.", "urgent"),
    ("Urgent: suspicious login detected on your account", "urgent"),
    ("Action required: your password will expire in 10 minutes", "urgent"),
    ("Payment failed for order #1024, retry immediately", "urgent"),
    ("Security alert: new device signed in from Mumbai", "urgent"),
    ("Verification code: 739104 valid for 5 minutes", "urgent"),
    ("Critical server outage detected on production", "urgent"),
    ("Account suspended due to unusual activity", "urgent"),
    ("Immediate attention needed: card declined", "urgent"),
    ("Reset your password using code 551290", "urgent"),
    ("Emergency maintenance starting in 15 minutes", "urgent"),
    ("Two-factor authentication code is 884210", "urgent"),
    ("Your flight gate has changed to B12, boarding now", "urgent"),
    ("Warning: storage limit 99% full", "urgent"),
    ("Alert: unauthorized transaction blocked", "urgent"),

    # --- info ---
    ("Your order #4521 has been shipped and is on the way", "info"),
    ("Monthly invoice for December is now available", "info"),
    ("Thank you for your payment. Receipt attached.", "info"),
    ("Your support ticket #883 has been updated", "info"),
    ("Reminder: team standup meeting tomorrow at 10 AM", "info"),
    ("Delivery confirmed: your package arrived at the front door", "info"),
    ("Welcome to Smart Notification Service!", "info"),
    ("Your subscription has been renewed successfully", "info"),
    ("Weekly activity summary is ready to view", "info"),
    ("Profile details updated successfully", "info"),
    ("Booking confirmed for Friday at 7:00 PM", "info"),
    ("Your refund of Rs. 499 has been initiated", "info"),
    ("New comment on your project document", "info"),
    ("Report generation complete, ready for download", "info"),
    ("Check-in opens 24 hours before your departure", "info"),

    # --- promo ---
    ("Flash sale! Get 50% off on all electronics today", "promo"),
    ("Exclusive offer just for you: flat Rs. 300 discount", "promo"),
    ("Weekend deal: buy 1 get 1 free on selected items", "promo"),
    ("Limited time coupon code SAVE20 ends tonight", "promo"),
    ("Biggest festival sale of the year starts now!", "promo"),
    ("Upgrade to Pro and save 40% on annual plans", "promo"),
    ("Special discount unlocked for loyal customers", "promo"),
    ("New collection launched! Shop now for early access", "promo"),
    ("Free shipping on orders above Rs. 499 this week", "promo"),
    ("Mega clearance sale: up to 70% off everything", "promo"),
    ("Claim your bonus reward points before they expire", "promo"),
    ("Invite a friend and both get Rs. 200 cashback", "promo"),
    ("Hot deals inside: don't miss these price drops", "promo"),
    ("Subscribe now and get your first month free", "promo"),
    ("Cyber Monday specials are live — hurry!", "promo"),
]

texts = [text for text, _ in TRAINING_DATA]
labels = [label for _, label in TRAINING_DATA]

X_train, X_test, y_train, y_test = train_test_split(
    texts, labels, test_size=0.25, random_state=42, stratify=labels
)

model = Pipeline([
    ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2))),
    ("clf", LogisticRegression(max_iter=1000)),
])

model.fit(X_train, y_train)

preds = model.predict(X_test)
print("Evaluation on test split:")
print(classification_report(y_test, preds))

model_path = Path(__file__).resolve().parent / "model.joblib"
joblib.dump(model, model_path)
print(f"Model saved to {model_path}")