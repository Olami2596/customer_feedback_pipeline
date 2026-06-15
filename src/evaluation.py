import pandas as pd
from sklearn.metrics import accuracy_score
import logging


logging.basicConfig(
    filename="./logs/processing.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def evaluate_sentiment_accuracy(
    predictions_path="./outputs/enriched_reviews.csv",
    ground_truth_path="./data/ground_truth.csv"
):
    """
    Compares AI sentiment predictions against human labels.
    """

    predictions_df = pd.read_csv(predictions_path)
    ground_truth_df = pd.read_csv(ground_truth_path)

    merged_df = predictions_df.merge(
        ground_truth_df,
        on="id",
        how="inner"
    )

    accuracy = accuracy_score(
        merged_df["ground_truth_sentiment"],
        merged_df["sentiment"]
    )

    logger.info(f"Sentiment Accuracy: {accuracy:.2%}")

    incorrect = merged_df[
        merged_df["sentiment"] != merged_df["ground_truth_sentiment"]
    ]

    if incorrect.empty:
        logger.info("No misclassified reviews found.")
    else:
        logger.info("Misclassified Reviews:")
        logger.info(
            incorrect[
                ["id", "sentiment", "ground_truth_sentiment"]
            ].to_string(index=False)
        )

    return accuracy

if __name__ == "__main__":
    evaluate_sentiment_accuracy()