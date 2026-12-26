# Credit and Debit Card Data Scraper
A Python-based web scraping project that collects credit and debit card information from the official HDFC Bank website and converts the collected data into structured CSV and JSON formats.

## Project Overview
This project automates the collection of HDFC Bank credit and debit card information from its official website.
The scraper extracts available card details, organizes the collected information, removes duplicate records, and generates structured output files for further analysis.

## Features
- Scrapes credit card information.
- Scrapes debit card information.
- Extracts card names, descriptions, annual fees, benefits and badges where available.
- Collects source URLs and card detail URLs where available.
- Removes duplicate card records.
- Processes and cleans collected data.
- Exports data into CSV and JSON formats.
- Generates a summary report containing card statistics.

## Technologies Used
- Python
- Requests
- BeautifulSoup4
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
├── README.md
└── .gitignore
```
## Installation

### 1. Clone the repository
```bash
git clone https://github.com/kemkumar893-collab/credit-debit-card-data-scraper.git
```

### 2. Navigate to the project directory
```bash
cd credit-debit-card-data-scraper
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

## How to Run
Execute the main Python file:
```bash
python main.py
```
The program automatically:
1. Starts the web scraping process.
2. Collects credit and debit card information.
3. Removes duplicate records.
4. Processes and cleans the collected data.
5. Generates CSV and JSON files.
6. Creates a summary report.

## Output Files
| File | Description |
|---|---|
| `hdfc_cards.csv` | Raw scraped card data in CSV format |
| `hdfc_cards.json` | Raw scraped card data in JSON format |
| `processed_cards.csv` | Cleaned and structured CSV data |
| `processed_cards.json` | Cleaned and structured JSON data |
| `summary.json` | Summary of collected card records |

## Screenshots

### Scraping Execution
![Scraping Execution](screenshots/execution.png)

### Processed CSV Data
![Processed CSV](screenshots/processed_csv.png)

### Processed JSON Data
![Processed JSON](screenshots/processed_json.png)

## Data Source
Official HDFC Bank website:
- Credit Cards: https://www.hdfc.bank.in/credit-cards
- Debit Cards: https://www.hdfc.bank.in/debit-cards

## Note
The project collects publicly available information from the official HDFC Bank website. Some fields may show `Not available` when the information is not present in the accessible webpage content.
This project was developed for educational and internship purposes.

## Author
Kem Kumar