# Feedback Intelligence Platform

A production-style pipeline that validates, enriches, evaluates, logs, and reports on customer feedback data at scale.

---

## Summary

The Feedback Intelligence Platform transforms raw, unstructured customer reviews from CSV files into structured business intelligence. It automatically classifies sentiment, urgency, and issue categories, generates concise summaries, and exports enriched datasets ready for analytics and reporting.

The platform enables organisations to process customer feedback at scale using asynchronous AI orchestration, retry handling, observability, accuracy evaluation, and executive-ready reporting — reducing manual analysis time while improving the speed and consistency of operational decision-making.

---

## Architecture

                                   ┌─────────────────────┐
                                   │ input_reviews.csv  │
                                   └──────────┬──────────┘
                                              │
                                              ▼
                              ┌────────────────────────────┐
                              │ load_and_validate_reviews │
                              │        (Pandas)           │
                              └──────────┬────────────────┘
                                         │
                                         ▼
                              ┌────────────────────────────┐
                              │ ReviewInput Validation     │
                              │        (Pydantic)          │
                              └──────────┬────────────────┘
                                         │
                                         ▼
                              ┌────────────────────────────┐
                              │ asyncio.gather()          │
                              │ Concurrent Task Engine    │
                              └──────────┬────────────────┘
                                         │
                                         ▼
                           ┌───────────────────────────────┐
                           │ process_review()              │
                           │                               │
                           │ • Latency Tracking            │
                           │ • Token Tracking             │
                           │ • Error Handling             │
                           │ • Structured Validation      │
                           └───────────────┬──────────────┘
                                           │
                                           ▼
                           ┌───────────────────────────────┐
                           │ analyze_review()              │
                           │                               │
                           │ Aiohttp + Groq API           │
                           │ Tenacity Retry Logic         │
                           └───────────────┬──────────────┘
                                           │
                                           ▼
                           ┌───────────────────────────────┐
                           │ ReviewInsights Schema         │
                           │                               │
                           │ sentiment                    │
                           │ urgency                      │
                           │ category                     │
                           │ summary                      │
                           └───────────────┬──────────────┘
                                           │
                ┌──────────────────────────┼──────────────────────────┐
                │                          │                          │
                ▼                          ▼                          ▼
     ┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
     │ enriched_reviews │     │ processing.log   │     │ Metrics Tracking │
     │      .csv        │     │                  │     │                  │
     │                  │     │ INFO / WARNING   │     │ Latency          │
     │ Business Output  │     │ ERROR Events     │     │ Token Usage      │
     └─────────┬────────┘     └──────────────────┘     └──────────────────┘
               │
               ▼
     ┌─────────────────────────────┐
     │ evaluate_sentiment_accuracy │
     │      (Scikit-Learn)         │
     └─────────────┬───────────────┘
                   │
                   ▼
     ┌─────────────────────────────┐
     │      ground_truth.csv       │
     │ Accuracy Evaluation         │
     └─────────────┬───────────────┘
                   │
                   ▼
     ┌─────────────────────────────┐
     │      report.md              │
     │ Executive Summary           │
     │ Sentiment Analytics         │
     │ Cost Metrics                │
     │ Model Accuracy              │
     └─────────────────────────────┘

**Data Ingestion → Validation → AI Orchestration → Observability → Evaluation → Reporting**

---

## Features

- **Async AI Orchestration** — Concurrent review processing via `asyncio` and `aiohttp` with configurable semaphore-based rate control
- **Structured Validation** — Input and output schemas enforced with Pydantic; malformed rows are logged and skipped gracefully
- **Sentiment Classification** — Classifies each review as Positive, Negative, or Neutral
- **Urgency Detection** — Flags reviews as High, Medium, or Low urgency for triage prioritisation
- **Category Classification** — Routes reviews into Billing, Tech Support, Product Quality, Delivery, or Other
- **AI Summarisation** — Generates a concise summary for each review
- **Retry Handling** — Exponential backoff via Tenacity for resilient API calls
- **Observability** — Per-review latency tracking, token consumption metrics, and structured logging throughout
- **Accuracy Evaluation** — Compares AI predictions against ground truth labels using Scikit-Learn
- **Executive Reporting** — Auto-generates a Markdown report with sentiment breakdown, category analysis, performance metrics, and model accuracy

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| AI Model | groq/compound |
| Async Runtime | asyncio + aiohttp |
| Data Validation | Pydantic v2 |
| Data Processing | Pandas |
| Retry Logic | Tenacity |
| Evaluation | Scikit-Learn |
| Logging | Python logging module |
| Output Formats | CSV, Markdown |

---

## Project Structure

```text
customer_feedback_pipeline/
│
├── data/
│   ├── input_reviews.csv        # Raw customer reviews
│   └── ground_truth.csv         # Ground truth sentiment labels
│
├── logs/
│   └── processing.log           # Pipeline execution log
│
├── outputs/
│   ├── enriched_reviews.csv     # AI-enriched review dataset
│   └── report.md                # Executive summary report
│
├── src/
│   ├── pipeline.py              # Main pipeline orchestrator
│   ├── ai_client.py             # Groq API client
│   ├── evaluation.py            # Sentiment accuracy evaluation
│   └── config.py                # Environment configuration
│   
│
├── requirements.txt
├── .env
└── README.md
```

---

## Installation & Setup

### Prerequisites

- Python 3.11 or newer
- A [Groq API key](https://console.groq.com/)
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Olami2596/customer_feedback_pipeline/
cd customer_feedback_pipeline
```

### 2. Create a Virtual Environment

**Windows**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux**
```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key_here
MODEL_NAME=groq/compound
```

### 5. Add Input Data

Place your review dataset at `data/input_reviews.csv`:

| id | customer_review |
|----|-----------------|
| 1  | Delivery was late and support never replied |
| 2  | Product quality is amazing |
| 3  | App keeps crashing after update |

### 6. Add Ground Truth Labels (Optional)

To enable accuracy evaluation, create `data/ground_truth.csv`:

| id | ground_truth_sentiment |
|----|------------------------|
| 1  | Negative |
| 2  | Positive |
| 3  | Negative |

---

## Running the Pipeline

```bash
python src/pipeline.py
```

The pipeline will:

1. Load and validate reviews from CSV
2. Process reviews asynchronously via Groq API
3. Extract sentiment, urgency, category, and summary for each review
4. Track latency and token usage per request
5. Save the enriched dataset to CSV
6. Evaluate sentiment accuracy against ground truth labels
7. Generate an executive Markdown report

---

## Outputs

### Enriched Dataset — `outputs/enriched_reviews.csv`

| Field | Description |
|---|---|
| `id` | Original review ID |
| `review` | Raw customer review text |
| `sentiment` | Positive / Negative / Neutral |
| `urgency` | High / Medium / Low |
| `category` | Billing / Tech Support / Product Quality / Delivery / Other |
| `summary` | AI-generated one-line summary |
| `latency_ms` | API response time in milliseconds |
| `prompt_tokens` | Tokens consumed in the prompt |
| `completion_tokens` | Tokens consumed in the completion |

### Executive Report — `outputs/report.md`

- Total review volume
- Sentiment breakdown (%)
- Top issue categories (%)
- Average API latency
- Total token consumption
- Sentiment classification accuracy

### Processing Log — `logs/processing.log`

- Pipeline start and completion events
- Per-row validation results
- API retry attempts and failures
- Token and latency metrics
- Report generation status

---

## Troubleshooting

**401 Unauthorized**
Verify your `.env` file exists, `GROQ_API_KEY` is set correctly, and the key is active in your Groq account.

**429 Too Many Requests**
The pipeline retries automatically with exponential backoff via Tenacity. No action needed.

**Missing output files**
Check `logs/processing.log` for runtime or file-writing errors.

---
