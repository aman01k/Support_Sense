# SupportSense — AI-Powered Customer Support Ticket Intelligence

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=aman01k/Support_Sense&branch=main&path=streamlit_app.py)

An NLP system that reads a customer support message and predicts:

| Output | How |
|---|---|
| **Category** (11 types, e.g. REFUND, PAYMENT, ACCOUNT) | TF-IDF + Logistic Regression, trained on the Bitext dataset |
| **Sentiment** (Positive / Neutral / Negative) | VADER, a pre-trained sentiment analyser |
| **Urgency** (High / Medium / Low) + reason | Keyword business rules + sentiment score |

A Streamlit dashboard shows all tickets, most urgent first.

### Phase 2 (started)
- **Negation handling** in the urgency rules ("I was *not* charged twice" → Low), plus resolved-issue and typo rules
- **SQLite database** (`data/tickets.db`) instead of a CSV file
- **Team routing**: each ticket gets a team, a reply deadline (High 1 h · Medium 8 h · Low 24 h) and an alert if High
- **Real-data check** on 3,000 real English tickets (`notebooks/07_real_data_check.py`)
- **Trained urgency classifier** on real priority labels: 63% vs 34% for the rules (`notebooks/08_urgency_classifier.py`)

**Team:** Aman (230065) · Shashwat (230127)

## Live demo

This app is designed to deploy on [Streamlit Community Cloud](https://streamlit.io/cloud). After the repository is connected, the shareable app URL will be:

**https://support-sense.streamlit.app**

If that URL has not been activated yet, use the **Open in Streamlit** badge above or follow these steps:

1. Sign in to [share.streamlit.io](https://share.streamlit.io).
2. Select `aman01k/Support_Sense`, branch `main`, and file `streamlit_app.py`.
3. Click **Deploy**.
4. Copy the generated `*.streamlit.app` URL and share it.

The app only needs the checked-in model and data files; no secrets are required.

![Architecture](reports/architecture.png)

## Results
| Feature | Test set | Score |
|---|---|---|
| Category | 4,756 unseen Bitext messages | **99.6% accuracy, 0.997 macro F1** |
| Sentiment | 36 hand-labelled messages | **94% accuracy** |
| Urgency | 36 hand-labelled messages | **100% accuracy, High recall 100%** |
| Robustness | 18 edge cases (empty, emoji, non-English, HTML…) | **0 crashes** |
| Real tickets (Phase 2) | 3,000 English Tobi-Bueck tickets | Confidence 91% → 40%; 78% sent for review |
| Trained urgency model (Phase 2) | 4,750 real test tickets | **63% accuracy** (rules: 34%), High recall 66% |

## Setup (first time)
```
cd SupportSense
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Run the pipeline (in order)
```
.venv/bin/python notebooks/01_explore_data.py       # download + explore dataset
.venv/bin/python notebooks/02_prepare_data.py       # clean + train/test split
.venv/bin/python notebooks/03_train_model.py        # train + evaluate category model
.venv/bin/python notebooks/04_sentiment_urgency.py  # test sentiment + urgency
.venv/bin/python notebooks/05_final_tests.py        # edge-case tests
.venv/bin/python notebooks/06_architecture_diagram.py
.venv/bin/python notebooks/07_real_data_check.py    # Phase 2: test on real tickets
.venv/bin/python notebooks/08_urgency_classifier.py # Phase 2: train urgency model
```

## Run the dashboard
```
.venv/bin/streamlit run streamlit_app.py
```

## Project structure
```
SupportSense/
├── streamlit_app.py          # dashboard
├── src/
│   ├── preprocessing.py      # clean_text() - shared by training and app
│   ├── predict.py            # category model + confidence check
│   ├── sentiment.py          # VADER sentiment
│   ├── urgency.py            # urgency rules
│   ├── routing.py            # team + reply deadline + alert (Phase 2)
│   ├── analyzer.py           # analyze_ticket() - runs everything
│   └── storage.py            # SQLite database (Phase 2)
├── notebooks/                # 01-06 step-by-step scripts
├── data/
│   ├── raw/                  # downloaded datasets
│   ├── processed/            # train.csv, test.csv
│   ├── eval/                 # manual_samples.csv (hand-labelled)
│   └── tickets.db            # tickets saved by the dashboard (SQLite)
├── models/                  # category_model.joblib, urgency_model.joblib
├── reports/                  # confusion matrix, metrics, diagram, edge cases
└── docs/                     # step notes, PROJECT_REPORT.md, VIVA_QA.md
```

## Documentation
- [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md): full project report
- `docs/SupportSense_Project_Report.docx`: the same report as a Word document. After editing the Markdown, rebuild it with `node tools/build_report_docx.js` (first time: `cd tools && npm install`)
- [docs/VIVA_QA.md](docs/VIVA_QA.md): viva questions and answers
- `docs/01`–`05`: detailed notes for each phase
- `docs/presentation/phase2/`: Phase 2 deck (`SupportSense_Phase2_Presentation.pdf`) and script with run/demo guide (`SupportSense_Phase2_Script.pdf`, rebuilt by `tools/build_phase2_script_pdf.py`)
