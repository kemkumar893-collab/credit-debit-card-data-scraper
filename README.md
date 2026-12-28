# Credit and Debit Card Data Scraper

## Project Overview
A Python-based web scraping project that collects credit and debit card information from the HDFC Bank website and converts the extracted information into structured CSV and JSON formats.

## How it works
1. Reads the credit and debit listing pages.
2. Finds each card's own page (listing links, sitemap, then verified URL guesses).
3. Reads the detail page and the fees-and-charges page.
4. Writes validated fields. Anything not found stays `Not available`.

## Setup and run
```bash
pip install -r requirements.txt
playwright install chromium
python -m unittest discover -s tests
python main.py --limit 3   # quick test
python main.py             # full run
```

## Output
`output/hdfc_cards.csv`, `output/hdfc_cards.json`, `output/summary.json` (includes how many cards have each field filled).

## Fields
bank_name, card_name, card_type, network, description, annual_fee, joining_fee, renewal_fee, fee_waiver_condition, benefits, cashback, reward_points, lounge_access, insurance, transaction_limits, eligibility, other_charges, detail_url, fee_source_url, source_url, scrape_status, scraped_on

## Limitations
- Text fields are matched by keywords. Spot-check them against the source URLs.
- Data published only inside PDFs (for example the MITC) is not extracted.

## Data Source

[HDFC Bank Official Website](https://www.hdfc.bank.in/)

## Author

Kem Kumar

## License

This project is developed for educational and internship purposes.