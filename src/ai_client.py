import aiohttp
import asyncio
import logging
import os

from config import GROQ_API_KEY, MODEL_NAME
from tenacity import (
    retry,
    stop_after_attempt,
    retry_if_exception_type,
    before_sleep_log,
    wait_exponential_jitter
)


# Ensure logs directory exists
os.makedirs("./logs", exist_ok=True)

logging.basicConfig(
    filename="./logs/processing.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

class RetryableAPIError(Exception):
    pass

class NonRetryableAPIError(Exception):
    pass

@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential_jitter(
        initial=5,
        max=20
    ),
    retry=retry_if_exception_type(RetryableAPIError),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)

async def analyze_review(review_text: str) -> dict:
    """
    Sends a customer review to Groq and returns the model response.
    """

    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL_NAME,
        "response_format": {
            "type": "json_object"
        },
        "messages": [
            {
              "role": "system",
              "content": """
                You are a customer feedback analysis system.

                Analyze the customer review and return ONLY a valid JSON object.

                The JSON must contain exactly these fields:

                {
                  "sentiment": "Positive | Negative | Neutral",
                  "urgency": "High | Medium | Low",
                  "category": "Billing | Tech Support | Product Quality | Delivery | Other",
                  "summary": "A concise summary of the customer's issue or feedback"
                }

                Rules:
                - Return JSON only.
                - Do not include markdown.
                - Do not include explanations.
                - Do not wrap the JSON in code fences.
                - sentiment must be one of: Positive, Negative, Neutral.
                - urgency must be one of: High, Medium, Low.
                - category must be one of: Billing, Tech Support, Product Quality, Delivery, Other.
                """
            },
            {
              "role": "user",
              "content": review_text
            }
        ],
        "temperature": 0
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(
            url,
            headers=headers,
            json=payload,
        ) as response:

            # Retry on rate limits
            if response.status == 429:
                raise RetryableAPIError(
                    "Groq rate limit exceeded."
                )

            # Retry on server errors
            if 500 <= response.status < 600:
                raise RetryableAPIError(
                    f"Groq server error: {response.status}"
                )

            # Fail immediately on bad requests
            if 400 <= response.status < 500:
                error_text = await response.text()

                raise NonRetryableAPIError(
                    f"Client error {response.status}: {error_text}"
                )

            response.raise_for_status()

            return await response.json()

            # response.raise_for_status()

            # data = await response.json()

            # # Extract model output and convert JSON string -> dict
            # content = data["choices"][0]["message"]["content"]

            # return json.loads(content)

async def main():
    review = "Delivery was late and support never replied. I am very disappointed."

    result = await analyze_review(review)

    print("\nGroq Response:")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())