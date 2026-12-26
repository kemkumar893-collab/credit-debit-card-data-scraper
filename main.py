
import subprocess
import sys
from pathlib import Path

from data_processor import process_cards


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"


def main():

    print("\n======================================")
    print(" CREDIT AND DEBIT CARD DATA SCRAPER")
    print("======================================")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    scraper_file = BASE_DIR / "scraper.py"

    if not scraper_file.exists():
        print("\nError: scraper.py not found!")
        sys.exit(1)

    print("\nStep 1: Starting web scraping...\n")

    result = subprocess.run(
        [sys.executable, str(scraper_file)],
        cwd=BASE_DIR
    )

    if result.returncode != 0:
        print("\nScraping failed. Check scraper.py.")
        sys.exit(result.returncode)

    print("\nStep 2: Processing collected data...\n")

    try:
        cards = process_cards()

        print("\n======================================")
        print(" PROJECT COMPLETED SUCCESSFULLY")
        print("======================================")

        print("Total records processed:", len(cards))

        print("\nOutput files:")

        output_files = [
            "hdfc_cards.csv",
            "hdfc_cards.json",
            "processed_cards.csv",
            "processed_cards.json",
            "summary.json"
        ]

        missing_files = []

        for filename in output_files:

            file_path = OUTPUT_DIR / filename

            if file_path.exists():
                print("[OK]", filename)
            else:
                print("[MISSING]", filename)
                missing_files.append(filename)

        if missing_files:
            print("\nWarning: Some output files are missing.")

    except (FileNotFoundError, ValueError, OSError) as error:
        print("\nProcessing error:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()
