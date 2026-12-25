from pathlib import Path
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.dummy import DummyClassifier
import csv

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "dataset.csv"
MODEL_PATH = BASE_DIR / "model.joblib"
VALID_LABELS = {"urgent", "info", "promo"}


def load_dataset(path: Path) -> tuple[list[str], list[str]]:
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")

    texts: list[str] = []
    labels: list[str] = []
    seen: set[tuple[str, str]] = set()

    with path.open(mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not {"text", "label"}.issubset(set(reader.fieldnames or [])):
            raise ValueError("CSV must contain 'text' and 'label' columns.")

        for row_num, row in enumerate(reader, start=2):
            text = (row.get("text") or "").strip()
            label = (row.get("label") or "").strip().lower()

            if not text or not label:
                continue  # skip blank lines
            if label not in VALID_LABELS:
                print(f"Skipping row {row_num}: invalid label '{label}'")
                continue

            key = (text.lower(), label)
            if key in seen:
                continue  # skip exact duplicates
            seen.add(key)

            texts.append(text)
            labels.append(label)

    if len(texts) < 6:
        raise ValueError(f"Need at least 6 valid rows to train, got {len(texts)}.")

    return texts, labels


def build_pipeline() -> Pipeline:
    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                sublinear_tf=True,
            ),
        ),
        ("clf", LogisticRegression(max_iter=1000)),
    ])


def main() -> None:
    texts, labels = load_dataset(DATASET_PATH)
    print(f"Loaded {len(texts)} unique rows from {DATASET_PATH.name}")

    counts = {lbl: labels.count(lbl) for lbl in sorted(VALID_LABELS)}
    print(f"Class distribution: {counts}\n")

    model = build_pipeline()

    # Cross-validation only when smallest class has at least 5 samples
    if min(counts.values()) >= 5:
        cv_scores = cross_val_score(model, texts, labels, cv=5)
        print(f"5-fold CV accuracy: {cv_scores.mean():.2f} (+/- {cv_scores.std():.2f})\n")

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.25, random_state=42, stratify=labels
    )

    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    print("Evaluation on test split:")
    print(classification_report(y_test, preds))
    
    labels_order = sorted(VALID_LABELS)
    print(f"Confusion matrix (rows=actual, cols=predicted, order={labels_order}):")
    print(confusion_matrix(y_test, preds, labels=labels_order))
    print()

    baseline = DummyClassifier(strategy="most_frequent")
    baseline.fit(X_train, y_train)
    baseline_acc = baseline.score(X_test, y_test)
    print(f"Majority-class baseline accuracy: {baseline_acc:.2f} ({baseline_acc * 100:.1f}%)\n")

    # Refit on full dataset before saving so the shipped model uses all rows
    model.fit(texts, labels)
    joblib.dump(model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")


if __name__ == "__main__":
    main()