
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

from pii_masking import mask_pii


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# OpenRouter configuration
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")


# Step 1: Get details separately from the user
def get_user_input():

    print("\n===== DAY 42: PII DATA CLEANSING =====")

    email = input("Enter Email Address: ").strip()
    mobile = input("Enter Mobile Number: ").strip()
    aadhaar = input("Enter Aadhaar Number: ").strip()
    pan = input("Enter PAN Number: ").strip()

    if not email or not mobile or not aadhaar or not pan:
        raise ValueError("Please enter all four details.")

    return (
        f"Email: {email}\n"
        f"Mobile: {mobile}\n"
        f"Aadhaar: {aadhaar}\n"
        f"PAN: {pan}"
    )


# Step 2: Generate an AI response using OpenRouter
def generate_ai_response(cleaned_text):

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise ValueError("OpenRouter API key is missing from .env")

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a PII data cleansing assistant. "
                    "Review the sanitized employee information. "
                    "Identify which categories of personal information "
                    "have been masked. Confirm that the masking was "
                    "successful. Never ask for the original personal "
                    "information or attempt to recover it."
                )
            },
            {
                "role": "user",
                "content": cleaned_text
            }
        ],
        "temperature": 0.2,
        "max_tokens": 800,
        "stream": False
    }

    response = requests.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=60
    )

    # Check HTTP status
    response.raise_for_status()

    # Convert response into JSON
    try:
        data = response.json()
    except ValueError:
        raise RuntimeError("OpenRouter returned invalid JSON.")

    # Check API errors
    if data.get("error"):
        raise RuntimeError(
            f"OpenRouter error: {data['error']}"
        )

    # Check response choices
    choices = data.get("choices", [])

    if not choices:
        raise RuntimeError("OpenRouter returned no response choices.")

    choice = choices[0]

    if choice.get("error"):
        raise RuntimeError(
            f"Model error: {choice['error']}"
        )

    # Extract AI message
    message = choice.get("message") or {}
    content = message.get("content")

    # Handle different response formats
    if isinstance(content, list):

        text_parts = []

        for part in content:
            if isinstance(part, dict):
                text_value = part.get("text")

                if isinstance(text_value, str):
                    text_parts.append(text_value)

            elif isinstance(part, str):
                text_parts.append(part)

        content = "\n".join(text_parts)

    # Handle empty AI response
    if not isinstance(content, str) or not content.strip():

        finish_reason = choice.get("finish_reason")
        actual_model = data.get("model", MODEL)
        generation_id = data.get("id", "Not available")

        raise RuntimeError(
            "AI returned an empty response. "
            f"Model: {actual_model}, "
            f"Finish reason: {finish_reason}, "
            f"Generation ID: {generation_id}"
        )

    return content.strip(), data.get("model", MODEL)


# Step 3: Main application
def main():

    try:

        # Accept user details
        original_text = get_user_input()

        # Detect and mask sensitive information
        result = mask_pii(original_text)

        cleaned_text = result["cleaned_text"]

        # Display masked output
        print("\n========== MASKED OUTPUT ==========")
        print(cleaned_text)

        # Display detection summary
        print("\n========== DETECTION SUMMARY ==========")

        print("Detected PII:", result["detected_counts"])

        print("Total values masked:", result["total_masked"])

        # Ask permission before sending data
        print("\nOnly masked information will be sent to OpenRouter.")

        confirmation = input(
            "Send masked data to AI? (y/n): "
        ).strip().lower()

        if confirmation != "y":

            print("\nAI request cancelled.")
            print("No information was sent to OpenRouter.")

            return

        # Send cleaned data to AI
        print("\nSending masked data to OpenRouter...")

        ai_response, actual_model = generate_ai_response(
            cleaned_text
        )

        # Display AI response
        print("\n========== AI RESPONSE ==========")

        print("Model used:", actual_model)

        print("\n" + ai_response)

        print("\nPII cleansing completed successfully!")

    except requests.Timeout:

        print("\nOpenRouter request timed out.")

    except requests.HTTPError as error:

        status_code = (
            error.response.status_code
            if error.response is not None
            else "Unknown"
        )

        print(f"\nOpenRouter HTTP error: {status_code}")
        print("Check API key, model availability and usage limits.")

    except requests.RequestException:

        print("\nUnable to connect to OpenRouter.")

        print("Check your internet connection.")

    except (ValueError, RuntimeError, TypeError) as error:

        print("\nProcessing error:")
        print(error)


# Program entry point
if __name__ == "__main__":
    main()
