"""Step 8 (Phase 2): First trained urgency classifier.

Our urgency rules were written for short Bitext-style messages. Step 7 showed
they don't transfer well to real tickets. The fix in our plan is to LEARN urgency
from priorities that support agents assign. We have no company data, so we use
the priority labels of the English Tobi-Bueck tickets as a stand-in.

Same recipe as the category model: TF-IDF + Logistic Regression, stratified
80/20 split, seed 42, duplicates removed, TF-IDF fitted on training data only.
We compare it with our rules on the SAME test tickets.

Run:  .venv/bin/python notebooks/08_urgency_classifier.py
"""
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))
from src.preprocessing import clean_text  # noqa: E402
from src.sentiment import analyze_sentiment  # noqa: E402
from src.urgency import detect_urgency  # noqa: E402

REPORT = ROOT / "reports" / "urgency_classifier.txt"
MODEL_PATH = ROOT / "models" / "urgency_model.joblib"
PRIORITY_TO_URGENCY = {"critical": "High", "high": "High", "medium": "Medium",
                       "low": "Low", "very_low": "Low"}
lines = []


def say(text=""):
    print(text)
    lines.append(str(text))


# 1. Data: English real tickets with priority labels
raw = pd.read_csv(ROOT / "data" / "raw" / "tickets.csv")
df = raw[raw["language"] == "en"].copy()
df["text"] = (df["subject"].fillna("") + ". " + df["body"].fillna("")).str.replace("\\n", " ", regex=False)
df["urgency"] = df["priority"].map(PRIORITY_TO_URGENCY)
df["clean"] = df["text"].map(clean_text)
before = len(df)
df = df[df["clean"].str.split().str.len() >= 2].drop_duplicates("clean")
say(f"English tickets: {before:,} -> {len(df):,} after removing empty/duplicate texts")
say("Label share (%): " + df["urgency"].value_counts(normalize=True).mul(100).round(1).to_dict().__str__())

train, test = train_test_split(df, test_size=0.2, stratify=df["urgency"], random_state=42)
say(f"Train {len(train):,} / Test {len(test):,} (stratified, seed 42)")

# 2. Train
model = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
    ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
])
model.fit(train["clean"], train["urgency"])
pred = model.predict(test["clean"])

# 3. Our rules on the same test tickets
scores = test["text"].map(lambda t: analyze_sentiment(t)["score"])
rules = [detect_urgency(t, s)["urgency"] for t, s in zip(test["text"], scores)]

majority = test["urgency"].value_counts().idxmax()


def summary(name, y_pred):
    acc = accuracy_score(test["urgency"], y_pred)
    high = recall_score(test["urgency"], y_pred, labels=["High"], average="macro")
    say(f"   {name:<22} accuracy {acc:.0%}   High recall {high:.0%}")
    return acc


say("\nRESULTS on the same test tickets")
summary(f"Always '{majority}'", [majority] * len(test))
summary("Our rules (Phase 1)", rules)
summary("Trained model (Phase 2)", pred)
say("\nTrained model, per class:")
say(classification_report(test["urgency"], pred, zero_division=0))

# 4. What it learned
clf, vocab = model.named_steps["clf"], model.named_steps["tfidf"].get_feature_names_out()
say("Strongest words per urgency level:")
for i, label in enumerate(clf.classes_):
    top = vocab[clf.coef_[i].argsort()[-8:][::-1]]
    say(f"   {label:<7} {', '.join(top)}")

say("\nNote: these labels are noisy (e.g. a data breach labelled 'medium'), so no model "
    "can score very high. With real agent priorities this should improve.")

joblib.dump(model, MODEL_PATH)
REPORT.write_text("\n".join(lines) + "\n")
print(f"\nSaved {MODEL_PATH.relative_to(ROOT)} and {REPORT.relative_to(ROOT)}")
