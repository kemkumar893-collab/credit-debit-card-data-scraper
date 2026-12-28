"""Order the fields, fill gaps honestly and write CSV, JSON and summary."""

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from extractors import NA

OUTPUT_DIR = Path(__file__).resolve().parent / "output"

FIELDS = [
    "bank_name", "card_name", "card_type", "network", "description",
    "annual_fee", "joining_fee", "renewal_fee", "fee_waiver_condition",
    "benefits", "cashback", "reward_points", "lounge_access", "insurance",
    "transaction_limits", "eligibility", "other_charges",
    "detail_url", "fee_source_url", "source_url", "scrape_status", "scraped_on",
]


def save_outputs(cards):
    OUTPUT_DIR.mkdir(exist_ok=True)
    table = pd.DataFrame(cards).reindex(columns=FIELDS).fillna(NA)
    table = table.drop_duplicates(subset=["card_name", "card_type"])

    table.to_csv(OUTPUT_DIR / "hdfc_cards.csv", index=False, encoding="utf-8-sig")
    table.to_json(OUTPUT_DIR / "hdfc_cards.json", orient="records", indent=4, force_ascii=False)

    summary = {
        "bank": "HDFC Bank",
        "total_cards": len(table),
        "credit_cards": int((table.card_type == "Credit").sum()),
        "debit_cards": int((table.card_type == "Debit").sum()),
        "detail_pages_found": int((table.scrape_status == "ok").sum()),
        "fees_pages_found": int((table.fee_source_url != NA).sum()),
        "fields_filled": {f: int((table[f] != NA).sum()) for f in FIELDS[3:17]},
        "processed_on": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    (OUTPUT_DIR / "summary.json").write_text(json.dumps(summary, indent=4), encoding="utf-8")
    print("\n" + json.dumps(summary, indent=4))
