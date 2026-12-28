"""HDFC Bank card scraper: listing pages -> detail pages -> fees pages."""

import argparse
import re
import sys
import time
from datetime import datetime
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from data_processor import save_outputs
from extractors import (NA, clean, detect_network, extract_fields, join_unique,
                        meta_description, page_lines)

BANK_NAME = "HDFC Bank"
SITE = "https://www.hdfc.bank.in"
LISTINGS = {"Credit": f"{SITE}/credit-cards", "Debit": f"{SITE}/debit-cards"}
DELAY_SECONDS = 1.5

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9",
})
robots = RobotFileParser()
cache = {}
use_browser = True


def load_robots():
    try:
        response = session.get(f"{SITE}/robots.txt", timeout=30)
        robots.parse(response.text.splitlines() if response.ok else [])
    except requests.RequestException:
        robots.parse([])


def render(url):
    """Playwright fallback for JavaScript-rendered pages."""
    if not use_browser:
        return None
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                if response is None or not response.ok:
                    return None
                page.wait_for_timeout(4000)
                return page.content()
            finally:
                browser.close()
    except Exception as error:  # browser missing, timeout, etc.
        print("   Browser fallback failed:", str(error).splitlines()[0])
        return None


def fetch(url, marker=None):
    """Return HTML, or None. Uses the browser if the plain response looks empty."""
    if url in cache:
        return cache[url]
    if not robots.can_fetch(session.headers["User-Agent"], url):
        print("   Blocked by robots.txt:", url)
        return None

    html, status = None, None
    for attempt in range(3):
        time.sleep(DELAY_SECONDS * (attempt + 1))
        try:
            response = session.get(url, timeout=30)
            status = response.status_code
            if response.ok:
                response.encoding = "utf-8"
                html = response.text
            if status < 500 and status != 429:
                break
        except requests.RequestException as error:
            print("   Request error:", error)

    thin = html is not None and (
        (marker and marker not in html) or len(page_lines(html)) < 5
    )
    if status != 404 and (html is None or thin):
        html = render(url) or html

    cache[url] = html
    return html


def normalise(name):
    name = name.lower().replace("millenia", "millennia").replace("+", " plus ")
    name = re.sub(r"['’]", "", name)
    words = re.findall(r"[a-z0-9]+", name)
    return [w for w in words if w not in {"hdfc", "bank", "credit", "debit", "card"}]


def card_block(title):
    """Largest ancestor that still holds only this one card title."""
    block = title.parent
    for parent in title.parents:
        if parent.name in ("body", "html") or len(parent.find_all("h3", class_="card-Title")) > 1:
            break
        block = parent
    return block


def card_links(soup, page_url):
    """All links that look like an individual card page."""
    links = set()
    for tag in soup.find_all("a", href=True):
        url = urljoin(page_url, tag["href"].strip()).split("#")[0].split("?")[0].rstrip("/")
        path = urlsplit(url).path.removesuffix(".html")
        if urlsplit(url).netloc == urlsplit(SITE).netloc and \
                re.fullmatch(r"(/personal/pay/cards)?/(credit|debit)-cards/[\w+-]+", path):
            links.add(url)
    return links


def sitemap_links():
    """Card page URLs listed in the sitemap (follows one level of sitemap index)."""
    queue, found, seen = [f"{SITE}/sitemap.xml"], set(), set()
    while queue and len(seen) < 25:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            response = session.get(url, timeout=30)
            if not response.ok:
                continue
        except requests.RequestException:
            continue
        for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>", response.text):
            if loc.endswith(".xml"):
                queue.append(loc)
            elif re.search(r"/(credit|debit)-cards/[\w+-]+(\.html)?/?$", loc):
                found.add(loc.rstrip("/"))
    return found


def page_matches(html, card_name):
    """Check the page heading/title really belongs to this card."""
    soup = BeautifulSoup(html, "html.parser")
    heading = " ".join(t.get_text(" ") for t in soup.find_all(["title", "h1"]))
    return set(normalise(card_name)) <= set(normalise(heading)) or \
        "".join(normalise(card_name)) in "".join(normalise(heading))


def find_detail_page(card, known_links):
    """Try exact slug matches first, then guessed URLs. Every hit is verified."""
    words = normalise(card["card_name"])
    folder = f"/{card['card_type'].lower()}-cards/"

    exact = [u for u in known_links
             if folder in u and "".join(normalise(u.split("/")[-1].removesuffix(".html"))) == "".join(words)]

    full_slug = re.sub(r"[^a-z0-9]+", "-", card["card_name"].lower().replace("+", " plus ")
                       .replace("'", "")).strip("-")
    guesses = [f"{SITE}{folder}{full_slug}", f"{SITE}{folder}{'-'.join(words)}-{card['card_type'].lower()}-card"]

    for url in dict.fromkeys(card.pop("_links") + exact + guesses):
        if folder not in url:
            continue
        html = fetch(url)
        if html and page_matches(html, card["card_name"]):
            return url, html
    return NA, None


def listing_cards(card_type, url):
    html = fetch(url, marker="card-Title")
    if not html:
        print("Could not fetch listing:", url)
        return [], set()
    soup = BeautifulSoup(html, "html.parser")
    cards = []
    other = "debit" if card_type == "Credit" else "credit"

    for title in soup.find_all("h3", class_="card-Title"):
        name = clean(title.get_text(" ", strip=True))
        if not re.search(r"\bcard\b", name, re.I) or re.search(rf"\b{other}\s+card\b", name, re.I):
            continue
        block = card_block(title)
        desc = block.find("p", class_="card-desc")
        cards.append({
            "bank_name": BANK_NAME,
            "card_name": name,
            "card_type": card_type,
            "description": clean(desc.get_text(" ", strip=True)) if desc else NA,
            "source_url": url,
            "_links": sorted(card_links(block, url)),
            "_features": [("Features", clean(li.get_text(" ", strip=True)))
                          for li in block.find_all("li")],
        })

    # The listing repeats some cards (carousels, two spellings of Millennia)
    unique = {}
    for card in cards:
        key = tuple(normalise(card["card_name"]))
        if key not in unique:
            unique[key] = card
        else:
            first = unique[key]
            first["_links"] = sorted(set(first["_links"] + card["_links"]))
            first["_features"] += card["_features"]
            if first["description"] == NA:
                first["description"] = card["description"]
    return list(unique.values()), card_links(soup, url)


def enrich(card, known_links):
    features = card.pop("_features")
    detail_url, html = find_detail_page(card, known_links)
    lines, fee_url, status = [], NA, "detail_page_not_found"

    if html:
        status = "ok"
        lines = page_lines(html)
        if card["description"] == NA:
            card["description"] = meta_description(html)

        base = detail_url.removesuffix(".html")
        linked = [urljoin(detail_url, a["href"])
                  for a in BeautifulSoup(html, "html.parser").find_all("a", href=True)
                  if "fees-and-charges" in a["href"] and card["card_type"].lower() in a["href"]]
        for url in dict.fromkeys([f"{base}/fees-and-charges"] + linked[:1]):
            fee_html = fetch(url)
            if fee_html and page_matches(fee_html, card["card_name"]):
                fee_url = url
                lines = page_lines(fee_html) + lines  # fees page takes priority
                break

    all_lines = lines + features
    card.update(extract_fields(all_lines))
    if card["benefits"] == NA:
        card["benefits"] = join_unique(t for _, t in features)
    card["network"] = detect_network(card["card_name"], " ".join(t for _, t in lines))
    card["detail_url"] = detail_url
    card["fee_source_url"] = fee_url
    card["scrape_status"] = status
    card["scraped_on"] = datetime.now().astimezone().isoformat(timespec="seconds")
    return card


def run_scraper(limit=None, browser=True):
    global use_browser
    use_browser = browser
    load_robots()

    cards, links = [], set()
    for card_type, url in LISTINGS.items():
        print(f"\nReading {card_type} card listing...")
        found, page_links = listing_cards(card_type, url)
        print("Cards found:", len(found))
        cards += found[:limit]
        links |= page_links

    if not cards:
        print("No cards collected. Existing output files were left unchanged.")
        return []

    links |= sitemap_links()
    print("Card page URLs discovered:", len(links))

    for number, card in enumerate(cards, 1):
        print(f"[{number}/{len(cards)}] {card['card_name']}")
        try:
            enrich(card, links)
        except Exception as error:  # one bad page must not stop the whole run
            print("   Failed:", error)
            card.pop("_links", None)
            card.pop("_features", None)
            card["scrape_status"] = f"error: {error}"

    save_outputs(cards)
    return cards


def main():
    parser = argparse.ArgumentParser(description="Scrape HDFC Bank card details")
    parser.add_argument("--limit", type=int, help="cards per type, for a quick test")
    parser.add_argument("--no-browser", action="store_true", help="skip Playwright fallback")
    args = parser.parse_args()
    if not run_scraper(args.limit, not args.no_browser):
        sys.exit(1)


if __name__ == "__main__":
    main()
