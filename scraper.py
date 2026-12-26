
import csv
import json
import re
import sys
import requests

from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BANK_NAME = "HDFC Bank"

CARD_PAGES = [
    {
        "url": "https://www.hdfc.bank.in/credit-cards",
        "card_type": "Credit"
    },
    {
        "url": "https://www.hdfc.bank.in/debit-cards",
        "card_type": "Debit"
    }
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

FIELDNAMES = [
    "bank_name",
    "card_name",
    "card_type",
    "annual_fee",
    "description",
    "benefits",
    "badge",
    "detail_url",
    "source_url"
]


# ==========================================
# COMMON FUNCTIONS
# ==========================================

def clean_text(value):
    """Clean extra spaces and line breaks."""

    if not value:
        return "Not available"

    text = " ".join(str(value).split())

    return text if text else "Not available"


def get_page(url):
    """Fetch a webpage and return BeautifulSoup."""

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=30
        )

        response.raise_for_status()

        print("Successfully fetched:", url)

        return BeautifulSoup(
            response.text,
            "html.parser"
        )

    except requests.RequestException as error:
        print("Error fetching page:", url)
        print("Reason:", error)

        return None


# ==========================================
# CARD CONTAINER EXTRACTION
# ==========================================

def get_card_container(element):
    """
    Find the smallest suitable card container.
    Avoid selecting a large parent containing multiple cards.
    """

    # Prefer the known HDFC card container.
    card_box = element.find_parent(
        "div",
        class_="rightcard-area"
    )

    if card_box:
        return card_box

    # Controlled fallback: inspect nearby card/product containers.
    for parent in element.parents:

        if parent.name not in ["div", "article", "li"]:
            continue

        classes = " ".join(parent.get("class", []))

        if not re.search(
            r"card|product",
            classes,
            re.IGNORECASE
        ):
            continue

        titles = parent.find_all(
            "h3",
            class_="card-Title"
        )

        if len(titles) > 1:
            continue

        text = parent.get_text(" ", strip=True)

        if len(text) > 3000:
            continue

        return parent

    return None


# ==========================================
# CARD TYPE VALIDATION
# ==========================================

def is_correct_card_type(card_name, expected_type):
    """Prevent credit cards from entering debit results and vice versa."""

    name = card_name.lower()

    if expected_type == "Credit":
        if re.search(r"\bdebit\s+card\b", name):
            return False

    elif expected_type == "Debit":
        if re.search(r"\bcredit\s+card\b", name):
            return False

    return True


# ==========================================
# ANNUAL FEE EXTRACTION
# ==========================================

def get_annual_fee(text):
    """Extract fees only when a fee label is present."""

    patterns = [
        (
            r"(?:annual|joining|membership|renewal)"
            r"\s+fee\s*(?:is|of|:|-)?\s*"
            r"(?:₹|Rs\.?|INR)?\s*[\d,]+"
        ),
        (
            r"(?:₹|Rs\.?|INR)\s*[\d,]+"
            r"\s*(?:annual|joining|membership|renewal)"
            r"\s+fee"
        )
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            return clean_text(match.group(0))

    # Accept Lifetime Free only when explicitly connected to a fee label.
    lifetime_patterns = [
        r"(?:annual|joining|membership|renewal)"
        r"\s+fee.{0,50}lifetime\s+free",

        r"lifetime\s+free.{0,50}"
        r"(?:annual|joining|membership|renewal)\s+fee"
    ]

    for pattern in lifetime_patterns:

        if re.search(pattern, text, re.IGNORECASE):
            return "Lifetime Free"

    return "Not available"


# ==========================================
# DESCRIPTION EXTRACTION
# ==========================================

def get_description(card_box):
    """Extract the card description."""

    description_tag = card_box.find(
        "p",
        class_="card-desc"
    )

    if description_tag:
        return clean_text(
            description_tag.get_text(" ", strip=True)
        )

    return "Not available"


# ==========================================
# BADGE EXTRACTION
# ==========================================

def get_badge(card_box):
    """Extract promotional badges."""

    badge_tag = card_box.find(
        ["a", "span"],
        class_=re.compile(
            r"badge|tag|label",
            re.IGNORECASE
        )
    )

    if badge_tag:
        return clean_text(
            badge_tag.get_text(" ", strip=True)
        )

    return "Not available"


# ==========================================
# BENEFITS EXTRACTION
# ==========================================

def get_benefits(card_box, card_name, description, badge):
    """
    Extract list-based benefits only.
    Do not use descriptions or promotional badges as benefits.
    """

    benefits = []

    for item in card_box.find_all("li"):

        benefit = clean_text(
            item.get_text(" ", strip=True)
        )

        if benefit == "Not available":
            continue

        if benefit.lower() in [
            card_name.lower(),
            description.lower(),
            badge.lower()
        ]:
            continue

        if re.search(
            r"^(apply now|know more|learn more|view details|read more)$",
            benefit,
            re.IGNORECASE
        ):
            continue

        if benefit not in benefits:
            benefits.append(benefit)

    if benefits:
        return " | ".join(benefits)

    return "Not available"


# ==========================================
# DETAIL URL EXTRACTION
# ==========================================

def get_detail_url(card_box, page_url, card_name):
    """Find an individual card detail link without using the listing URL."""

    links = card_box.find_all(
        "a",
        href=True
    )

    valid_links = []

    for link in links:

        href = link.get("href", "").strip()

        if not href:
            continue

        if href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue

        full_url = urljoin(page_url, href)

        if not full_url.startswith(("http://", "https://")):
            continue

        if full_url.rstrip("/") == page_url.rstrip("/"):
            continue

        link_text = clean_text(
            link.get_text(" ", strip=True)
        ).lower()

        valid_links.append((full_url, link_text))

    if not valid_links:
        return "Not available"

    # Prefer links that clearly indicate more product information.
    detail_words = [
        "know more",
        "view details",
        "learn more",
        "view card",
        "explore"
    ]

    for full_url, link_text in valid_links:

        if any(word in link_text for word in detail_words):
            return full_url

    # Otherwise prefer a URL containing part of the card name.
    name_words = re.findall(
        r"[a-z0-9]+",
        card_name.lower()
    )

    for full_url, _ in valid_links:

        url_text = full_url.lower()

        if any(
            len(word) > 3 and word in url_text
            for word in name_words
        ):
            return full_url

    return "Not available"


# ==========================================
# CARD DATA EXTRACTION
# ==========================================

def extract_card_details(soup, card_type, page_url):
    """Extract card records from a category page."""

    card_elements = soup.find_all(
        "h3",
        class_="card-Title"
    )

    page_cards = []

    for element in card_elements:

        card_name = clean_text(
            element.get_text(" ", strip=True)
        )

        if card_name == "Not available":
            continue

        if not re.search(
            r"\bcard\b",
            card_name,
            re.IGNORECASE
        ):
            continue

        # Check whether the card belongs to this category.
        if not is_correct_card_type(card_name, card_type):
            print("Skipped mismatched card:", card_name)
            continue

        card_box = get_card_container(element)

        if card_box is None:
            print("Skipped card without a valid container:", card_name)
            continue

        description = get_description(card_box)
        badge = get_badge(card_box)

        card_text = clean_text(
            card_box.get_text(" ", strip=True)
        )

        annual_fee = get_annual_fee(card_text)

        benefits = get_benefits(
            card_box,
            card_name,
            description,
            badge
        )

        detail_url = get_detail_url(
            card_box,
            page_url,
            card_name
        )

        card_data = {
            "bank_name": BANK_NAME,
            "card_name": card_name,
            "card_type": card_type,
            "annual_fee": annual_fee,
            "description": description,
            "benefits": benefits,
            "badge": badge,
            "detail_url": detail_url,
            "source_url": page_url
        }

        page_cards.append(card_data)

    return page_cards


# ==========================================
# REMOVE DUPLICATES
# ==========================================

def remove_duplicates(cards):
    """Remove duplicate card records."""

    unique_cards = []
    seen_cards = set()

    for card in cards:

        unique_key = (
            card["bank_name"].strip().lower(),
            card["card_name"].strip().lower(),
            card["card_type"].strip().lower()
        )

        if unique_key not in seen_cards:

            seen_cards.add(unique_key)
            unique_cards.append(card)

    return unique_cards


# ==========================================
# SAVE CSV
# ==========================================

def save_csv(cards):
    """Save scraped data as CSV."""

    csv_path = OUTPUT_DIR / "hdfc_cards.csv"

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDNAMES
        )

        writer.writeheader()
        writer.writerows(cards)

    print("\nCSV file created:", csv_path)


# ==========================================
# SAVE JSON
# ==========================================

def save_json(cards):
    """Save scraped data as JSON."""

    json_path = OUTPUT_DIR / "hdfc_cards.json"

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            cards,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("JSON file created:", json_path)


# ==========================================
# SCRAPING SUMMARY
# ==========================================

def print_summary(cards):
    """Display scraping statistics."""

    credit_count = sum(
        1 for card in cards
        if card["card_type"] == "Credit"
    )

    debit_count = sum(
        1 for card in cards
        if card["card_type"] == "Debit"
    )

    print("\n========== SCRAPING SUMMARY ==========")

    print("Bank:", BANK_NAME)
    print("Total unique cards:", len(cards))
    print("Credit cards:", credit_count)
    print("Debit cards:", debit_count)

    print(
        "Scraped on:",
        datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    )


# ==========================================
# MAIN SCRAPER FUNCTION
# ==========================================

def run_scraper():
    """Run the complete HDFC card scraping process."""

    print("\n========== HDFC CARD SCRAPER ==========")

    scraped_cards = []
    successful_pages = 0

    for page in CARD_PAGES:

        card_type = page["card_type"]
        page_url = page["url"]

        print("\nScraping", card_type, "cards...")

        soup = get_page(page_url)

        if soup is None:
            print("Skipping", card_type, "cards.")
            continue

        successful_pages += 1

        page_cards = extract_card_details(
            soup,
            card_type,
            page_url
        )

        print("Cards found:", len(page_cards))

        scraped_cards.extend(page_cards)

    if successful_pages == 0:
        print("\nScraping failed: no pages could be fetched.")
        return False

    unique_cards = remove_duplicates(scraped_cards)

    if not unique_cards:
        print("\nNo card records were collected.")
        return False

    save_csv(unique_cards)
    save_json(unique_cards)

    print_summary(unique_cards)

    print("\nScraping completed successfully!")

    return True


if __name__ == "__main__":

    success = run_scraper()

    if not success:
        sys.exit(1)
