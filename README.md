# Credit and Debit Card Data Scraper

## Project Overview
A Python-based web scraping project that collects credit and debit card information from the HDFC Bank website and converts the extracted information into structured CSV and JSON formats.

## Project Objectives
- Scrape credit card information.
- Scrape debit card information.
- Extract card names, fees, descriptions, benefits and other available details.
- Clean and organize the collected data.
- Remove duplicate records.
- Generate structured CSV and JSON files.
- Generate a summary of the processed data.

## Technologies Used
- Python
- Requests
- BeautifulSoup
- CSV
- JSON
- Regular Expressions
- Git and GitHub

## Project Structure

```text
credit-debit-card-data-scraper/
│
├── output/
│   ├── hdfc_cards.csv
│   ├── hdfc_cards.json
│   ├── processed_cards.csv
│   ├── processed_cards.json
│   └── summary.json
│
├── screenshots/
│   ├── execution.png
│   ├── processed_csv.png
│   └── processed_json.png
│
├── scraper.py
├── data_processor.py
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

**1. Clone the repository**

```bash
git clone https://github.com/kemkumar893-collab/credit-debit-card-data-scraper.git
```

**2. Navigate to the project folder**

```bash
cd credit-debit-card-data-scraper
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

## How to Run

Execute the following command:

```bash
python main.py
```

The program automatically:

1. Fetches HDFC Bank credit and debit card pages.
2. Extracts available card information.
3. Removes duplicate records.
4. Saves raw scraped data.
5. Processes and cleans the collected data.
6. Generates processed CSV and JSON files.
7. Creates a summary report.

## Output Files

| File | Description |
|---|---|
| hdfc_cards.csv | Raw scraped data in CSV format |
| hdfc_cards.json | Raw scraped data in JSON format |
| processed_cards.csv | Cleaned and structured CSV data |
| processed_cards.json | Cleaned and structured JSON data |
| summary.json | Processing statistics |

## Data Fields

The project collects the following fields:

- Bank Name
- Card Name
- Card Type
- Annual Fee
- Description
- Benefits
- Badge
- Detail URL
- Source URL

Unavailable information is marked as `Not available`.

## Sample Execution Results

Latest recorded execution:

- Bank: HDFC Bank
- Total unique cards: 76
- Credit cards: 49
- Debit cards: 27

*Counts may change depending on the information available on the source website.*

## Screenshots

### Project Execution
![Execution Screenshot](screenshots/execution.png)

### Processed CSV Output
![Processed CSV](screenshots/processed_csv.png)

### Processed JSON Output
![Processed JSON](screenshots/processed_json.png)

## Data Source

[HDFC Bank Official Website](https://www.hdfc.bank.in/)

## Author

Kem Kumar

## License

This project is developed for educational and internship purposes.