
import re

PII_PATTERNS = {
    "email": re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),
    "aadhaar": re.compile(
        r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"
    ),
    "pan": re.compile(
        r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
        re.IGNORECASE
    ),
    "phone": re.compile(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
    )
}


def mask_pii(text):

    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    cleaned_text = text
    detected_counts = {}

    placeholders = {
        "email": "[EMAIL_MASKED]",
        "aadhaar": "[AADHAAR_MASKED]",
        "pan": "[PAN_MASKED]",
        "phone": "[PHONE_MASKED]"
    }

    for pii_type, pattern in PII_PATTERNS.items():
        cleaned_text, count = pattern.subn(
            placeholders[pii_type],
            cleaned_text
        )

        if count:
            detected_counts[pii_type] = count

    return {
        "cleaned_text": cleaned_text,
        "detected_counts": detected_counts,
        "total_masked": sum(detected_counts.values())
    }
