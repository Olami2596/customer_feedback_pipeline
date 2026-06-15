import pandas as pd
import time
import json
import random
import asyncio
import logging
import os
from pydantic import BaseModel,ValidationError
from typing import Literal
from ai_client import analyze_review
from evaluation import evaluate_sentiment_accuracy


os.makedirs("./logs", exist_ok=True)
os.makedirs("./outputs", exist_ok=True)

logging.basicConfig(
    filename="./logs/processing.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

class ReviewInput(BaseModel):
    id: int
    customer_review: str

class ReviewInsights(BaseModel):
    sentiment: Literal["Positive", "Negative", "Neutral"]
    urgency: Literal["High", "Medium", "Low"]
    category: Literal["Billing", "Tech Support", "Product Quality", "Delivery", "Other"]
    summary: str


def load_and_validate_reviews(csv_path: str):
    """
    Reads CSV and validates each row using ReviewInput.
    """

    df = pd.read_csv(csv_path, encoding="cp1252")

    validated_reviews = []

    for index, row in df.iterrows():
        try:
            # Convert row to dict and validate
            review = ReviewInput(
                id=row["id"],
                customer_review=row["customer_review"]
            )

            validated_reviews.append(review)

            logger.info(f"Validated row {index}: {review.model_dump()}")

        except ValidationError as e:
            logger.warning(f"Invalid row {index}: skipped due to validation error")
            print(e)
            continue

    return validated_reviews


async def process_review(review, semaphore):
    """
    Calls Groq API + tracks:
    - latency (ms)
    - token usage
    - validates output via Pydantic
    """

    try:
      async with semaphore:
        await asyncio.sleep(random.uniform(3.5, 5.5))

        start_time = time.perf_counter()
        response = await analyze_review(review.customer_review)
        end_time = time.perf_counter()

        latency_ms = (end_time - start_time) * 1000

        content = response["choices"][0]["message"]["content"]
        ai_data = json.loads(content)

        usage = response.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)

        insights = ReviewInsights.model_validate(ai_data)

        logger.info(
            f"Row {review.id} completed in {latency_ms:.2f}ms | "
            f"sentiment={insights.sentiment} | "
            f"urgency={insights.urgency}"
        )

        return {
            "id": review.id,
            "review": review.customer_review,
            **insights.model_dump(),

            # metrics
            "latency_ms": round(latency_ms, 2),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
        }

    except (ValidationError, json.JSONDecodeError) as e:
        logger.error(f"Validation error for Row {review.id}: {str(e)}")
        return None

    except Exception as e:
        logger.exception(f"Row {review.id} failed after retries")
        return None
    
def save_results_to_csv(results, output_path="./outputs/enriched_reviews.csv"):
    """
    Saves processed review results to CSV.
    """

    if not results:
        logger.warning("No results available to save.")
        return

    df = pd.DataFrame(results)

    columns = [
        "id",
        "review",
        "sentiment",
        "urgency",
        "category",
        "summary",
        "latency_ms",
        "prompt_tokens",
        "completion_tokens"
    ]

    df = df[columns]

    df.to_csv(output_path, index=False)

    logger.info(f"Saved {len(df)} enriched reviews to {output_path}")

def generate_markdown_report(results, accuracy, report_path="./outputs/report.md"):
    """
    Generates a business-friendly Markdown report.
    """

    if not results:
        logger.warning("No results available for report generation.")
        print("DEBUG: Exiting early — results is empty or None")
        return

    df = pd.DataFrame(results)

    total_reviews = len(df)

    
    # Sentiment Breakdown    
    sentiment_pct = (
        df["sentiment"]
        .value_counts(normalize=True)
        .mul(100)
        .round(2)
    )

    positive_pct = sentiment_pct.get("Positive", 0)
    negative_pct = sentiment_pct.get("Negative", 0)
    neutral_pct = sentiment_pct.get("Neutral", 0)

    
    # Category Breakdown    
    category_pct = (
        df["category"]
        .value_counts(normalize=True)
        .mul(100)
        .round(2)
    )

    category_lines = "\n".join(
        [
            f"- {category}: {percentage:.2f}%"
            for category, percentage in category_pct.items()
        ]
    )

    
    # Performance Metrics    
    avg_latency = df["latency_ms"].mean()

    total_prompt_tokens = df["prompt_tokens"].sum()
    total_completion_tokens = df["completion_tokens"].sum()
    total_tokens = total_prompt_tokens + total_completion_tokens
    
    # Markdown Content    
    report_content = (
f"""# Customer Feedback Intelligence Report

## Executive Summary

Total Reviews Processed: **{total_reviews}**

---

## Sentiment Breakdown

- Positive: {positive_pct:.2f}%
- Negative: {negative_pct:.2f}%
- Neutral: {neutral_pct:.2f}%

---

## Top Categories Identified

{category_lines}

---

## Performance & Cost Observability

- Average API Latency: {avg_latency:.2f} ms
- Prompt Tokens Consumed: {total_prompt_tokens}
- Completion Tokens Consumed: {total_completion_tokens}
- Total Tokens Consumed: {total_tokens}

---

## AI Model Accuracy

- Sentiment Classification Accuracy: {accuracy:.2%}
"""
    )

    with open(report_path, "w", encoding="utf-8") as file:
        file.write(report_content)


    
if __name__ == "__main__":
    reviews = load_and_validate_reviews("./data/input_reviews.csv")

    logger.info(f"Total valid reviews: {len(reviews)}")

    async def main():
      logger.info(f"Pipeline started: Processing {len(reviews)} reviews concurrently...")
      semaphore = asyncio.Semaphore(1)

      tasks = [
          process_review(review, semaphore)
          for review in reviews
      ]

      results = await asyncio.gather(*tasks)
      results = [r for r in results if r is not None]
      save_results_to_csv(results)

      accuracy = evaluate_sentiment_accuracy()     
      generate_markdown_report(
          results=results,
          accuracy=accuracy
      )
      
      logger.info(f"Total processed reviews: {len(results)}")
      logger.info("--- SYSTEM METRICS ---")
      if results:
          avg_latency = sum(r["latency_ms"] for r in results) / len(results)
      else:
          avg_latency = 0
      total_tokens = sum(r["total_tokens"] for r in results)
      logger.info(f"Avg Latency: {avg_latency:.2f} ms")
      logger.info(f"Total Tokens Used: {total_tokens}")

      logger.info(f"Pipeline finished: {len(results)} rows successfully processed.")

      return results

    final_results = asyncio.run(main())