import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scraper
from extractors import NA, detect_network, extract_fields, page_lines

FEES = """<html><title>Millennia Credit Card Fees</title><nav><li>Insurance menu</li></nav>
<h1>Millennia Credit Card Fees & Charges</h1><ul>
<li>Joining/renewal membership fee: ₹1,000 plus applicable taxes.</li>
<li>Renewal fee waived on spending ₹1 lakh or more in a year before renewal date.</li>
<li>8 Complimentary Domestic Lounge Access per calendar year</li>
<li>1% fuel surcharge waiver at all fuel stations</li></ul></html>"""


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.data = extract_fields(page_lines(FEES))

    def test_fees(self):
        for key in ("joining_fee", "renewal_fee", "annual_fee"):
            self.assertEqual(self.data[key], "₹1,000 plus applicable taxes")

    def test_waiver_is_not_fuel_waiver(self):
        self.assertIn("1 lakh", self.data["fee_waiver_condition"])
        self.assertNotIn("fuel", self.data["fee_waiver_condition"])

    def test_topics_and_menu_removed(self):
        self.assertIn("Lounge", self.data["lounge_access"])
        self.assertEqual(self.data["insurance"], NA)

    def test_spend_amount_is_not_a_fee(self):
        data = extract_fields([("", "Annual fee waived on spending ₹50,000")])
        self.assertEqual(data["annual_fee"], NA)

    def test_network(self):
        self.assertEqual(detect_network("RuPay Platinum Debit Card"), "RuPay")
        self.assertEqual(detect_network("Millennia", "Visa and MasterCard"), NA)


class CleanupTests(unittest.TestCase):
    def test_instructions_are_not_limits(self):
        data = extract_fields([("Limits", "Go to Cards > Manage Card > Manage Limits"),
                               ("", "Daily ATM withdrawal limit of ₹25,000")])
        self.assertEqual(data["transaction_limits"], "Daily ATM withdrawal limit of ₹25,000")

    def test_free_by_spending_is_a_waiver(self):
        data = extract_fields([("", "Renew your membership for free by spending Rs 50,000 in a year")])
        self.assertIn("50,000", data["fee_waiver_condition"])
        self.assertEqual(data["annual_fee"], NA)

    def test_apostrophe_and_spacing_in_names(self):
        self.assertEqual(scraper.normalise("Woman's Advantage Debit Card"), ["womans", "advantage"])
        html = "<h1>Diners Club Miles Credit Card</h1>"
        self.assertTrue(scraper.page_matches(html, "Diners ClubMiles Credit Card"))


class ReviewFixTests(unittest.TestCase):
    def test_income_line_is_kept(self):
        data = extract_fields([("Eligibility", "Net Monthly Income > ₹35,000")])
        self.assertIn("35,000", data["eligibility"])

    def test_renewal_fee_wins_over_other_annual_fee(self):
        data = extract_fields([("", "Annual fee: Rs. 199 + GST"),
                               ("", "Renewal fee: ₹2500 plus Applicable Taxes")])
        self.assertIn("2500", data["annual_fee"])


class ListingTests(unittest.TestCase):
    def test_full_block_links_and_duplicates(self):
        card = """<div class="tile"><div class="rightcard-area"><h3 class="card-Title">{}</h3></div>
        <ul><li>5% Cashback</li></ul><a href="/credit-cards/millennia-credit-card">Know More</a></div>"""
        html = card.format("Millennia Credit Card") + card.format("Millenia Credit Card")
        scraper.cache[scraper.LISTINGS["Credit"]] = html
        cards, links = scraper.listing_cards("Credit", scraper.LISTINGS["Credit"])
        self.assertEqual(len(cards), 1)
        self.assertTrue(cards[0]["_features"])
        self.assertEqual(len(links), 1)


if __name__ == "__main__":
    unittest.main()
