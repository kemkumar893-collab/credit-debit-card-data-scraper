
import csv
import json
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

INPUT_FILE = OUTPUT_DIR / "hdfc_cards.csv"
OUTPUT_CSV = OUTPUT_DIR / "processed_cards.csv"
OUTPUT_JSON = OUTPUT_DIR / "processed_cards.json"
SUMMARY_JSON = OUTPUT_DIR / "summary.json"


def clean_text(value):
    if not value:
        return "Not available"

    return " ".join(str(value).split())


def get_value(row, possible_names):
    for name in possible_names:
        value = row.get(name)

        if value and str(value).strip():
            return clean_text(value)

    return "Not available"


def process_cards():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Raw card CSV not found. Run the scraper first."
        )

    processed_cards = []
    seen_cards = set()

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            card = {
                "bank_name": get_value(
                    row, ["bank_name", "bank"]
                ),
                "card_name": get_value(
                    row, ["card_name", "name"]
                ),
                "card_type": get_value(
                    row, ["card_type", "type"]
                ).title(),
                "annual_fee": get_value(
                    row, ["annual_fee", "fee"]
                ),
                "description": get_value(
                    row, ["description", "card_description"]
                ),
                "benefits": get_value(
                    row, ["benefits", "benefit"]
                ),
                "badge": get_value(
                    row, ["badge", "tag"]
                ),
                "detail_url": get_value(
                    row, ["detail_url"]
                ),
                "source_url": get_value(
                    row, ["source_url"]
                )
            }

            if card["card_name"] == "Not available":
                continue

            unique_key = (
                card["bank_name"].lower(),
                card["card_name"].lower(),
                card["card_type"].lower()
            )

            if unique_key in seen_cards:
                continue

            seen_cards.add(unique_key)
            processed_cards.append(card)

    if not processed_cards:
        raise ValueError(
            "No valid card records found."
        )

    fieldnames = list(processed_cards[0].keys())

    with open(
        OUTPUT_CSV,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(processed_cards)

    with open(
        OUTPUT_JSON,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            processed_cards,
            file,
            indent=4,
            ensure_ascii=False
        )

    credit_count = sum(
        1 for card in processed_cards
        if card["card_type"].lower() == "credit"
    )

    debit_count = sum(
        1 for card in processed_cards
        if card["card_type"].lower() == "debit"
    )

    summary = {
        "bank": "HDFC Bank",
        "total_cards": len(processed_cards),
        "credit_cards": credit_count,
        "debit_cards": debit_count,
        "processed_on": datetime.now().strftime(
            "%d-%m-%Y %H:%M:%S"
        )
    }

    with open(
        SUMMARY_JSON,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4
        )

    print("\n========== DATA PROCESSING SUMMARY ==========")
    print("Total unique cards:", len(processed_cards))
    print("Credit cards:", credit_count)
    print("Debit cards:", debit_count)

    print("\nProcessed CSV:", OUTPUT_CSV)
    print("Processed JSON:", OUTPUT_JSON)
    print("Summary JSON:", SUMMARY_JSON)

    return processed_cards


if __name__ == "__main__":
    process_cards()
