"""Step 7 (Phase 2): How does SupportSense do on REAL tickets?

Bitext is template-generated, so our 99.6% is optimistic. We have no company
tickets, so we use the closest thing: the English tickets of the public
Tobi-Bueck dataset (data/raw/tickets.csv), written as real support emails.

Its labels don't match ours exactly, so we check three things:
  1. Confidence:  how often the category model is unsure (flagged for review),
                  compared with the Bitext test set.
  2. Urgency:     our rules vs the dataset's priority labels
                  (critical/high -> High, medium -> Medium, low/very_low -> Low).
  3. Routing:     tickets the dataset puts in "Billing and Payments" should go to
                  our Billing team.

Run:  .venv/bin/python notebooks/07_real_data_check.py
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, recall_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))
from src.predict import CONFIDENCE_THRESHOLD, load_model  # noqa: E402
from src.preprocessing import clean_text  # noqa: E402
from src.routing import route_ticket  # noqa: E402
from src.sentiment import analyze_sentiment  # noqa: E402
from src.urgency import detect_urgency  # noqa: E402

REPORT = ROOT / "reports" / "real_data_check.txt"
SAMPLE_SIZE = 3000          # enough for stable numbers, runs in under a minute
PRIORITY_TO_URGENCY = {"critical": "High", "high": "High", "medium": "Medium",
                       "low": "Low", "very_low": "Low"}

lines = []


def say(text=""):
    print(text)
    lines.append(str(text))


# 1. Load the English real tickets
raw = pd.read_csv(ROOT / "data" / "raw" / "tickets.csv")
df = raw[raw["language"] == "en"].copy()
df["text"] = (df["subject"].fillna("") + ". " + df["body"].fillna("")).str.replace("\\n", " ", regex=False)
df = df[df["text"].str.split().str.len() >= 2]
df["expected_urgency"] = df["priority"].map(PRIORITY_TO_URGENCY)
df = df.sample(min(SAMPLE_SIZE, len(df)), random_state=42).reset_index(drop=True)
say(f"Real English tickets used: {len(df):,} (random sample, seed 42)")
say(f"Average length: {df['text'].str.split().str.len().mean():.0f} words "
    f"(Bitext: about 9 words)")

# 2. Run the system
model = load_model()
probs = model.predict_proba(df["text"].map(clean_text))
df["category"] = model.classes_[probs.argmax(axis=1)]
df["confidence"] = probs.max(axis=1)
df["needs_review"] = df["confidence"] < CONFIDENCE_THRESHOLD
df["score"] = df["text"].map(lambda t: analyze_sentiment(t)["score"])
urg = [detect_urgency(t, s) for t, s in zip(df["text"], df["score"])]
df["urgency"] = [u["urgency"] for u in urg]
df["reason"] = [u["reason"] for u in urg]
df["team"] = [route_ticket(c, u["urgency"], u["reason"], r)["team"]
              for c, u, r in zip(df["category"], urg, df["needs_review"])]

# 3. Confidence: real vs Bitext
test = pd.read_csv(ROOT / "data" / "processed" / "test.csv")
bitext_conf = model.predict_proba(test["clean_text"].fillna("")).max(axis=1)
say("\n1. CATEGORY CONFIDENCE")
say(f"   Bitext test set : average {bitext_conf.mean():.0%}, "
    f"flagged for review {(bitext_conf < CONFIDENCE_THRESHOLD).mean():.1%}")
say(f"   Real tickets    : average {df['confidence'].mean():.0%}, "
    f"flagged for review {df['needs_review'].mean():.1%}")

# 4. Urgency vs real priority labels
say("\n2. URGENCY vs the dataset's priority labels")
say(f"   Accuracy: {accuracy_score(df.expected_urgency, df.urgency):.0%}")
say(f"   High recall (urgent tickets we caught): "
    f"{recall_score(df.expected_urgency, df.urgency, labels=['High'], average='macro'):.0%}")
say(classification_report(df.expected_urgency, df.urgency, zero_division=0))
say(pd.crosstab(df.expected_urgency, df.urgency, rownames=["label"], colnames=["ours"]).to_string())

# 5. Routing check on the one queue that clearly matches a team
billing = df[df["queue"] == "Billing and Payments"]
say("\n3. ROUTING")
say(f"   'Billing and Payments' tickets sent to our Billing team: "
    f"{(billing['team'] == 'Billing').mean():.0%} of {len(billing)}")
say(f"   Sent to Triage desk (model unsure): {(billing['team'] == 'Triage desk').mean():.0%}")

# 6. Examples
say("\n4. EXAMPLES")
for _, r in df.sample(5, random_state=3).iterrows():
    say(f"   [{r.priority} -> {r.urgency}, {r.category} {r.confidence:.0%}] {r.text[:90]}...")

REPORT.write_text("\n".join(lines) + "\n")
print(f"\nSaved to {REPORT.relative_to(ROOT)}")
