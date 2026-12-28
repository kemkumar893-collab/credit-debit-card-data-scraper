"""Pure parsing functions: HTML in, field values out. No network access."""

import json
import re

from bs4 import BeautifulSoup

NA = "Not available"

MONEY = r"(?:₹|Rs\.?|INR|`)\s*[\d,]+(?:\.\d+)?(?:\s*/-)?(?:\s*(?:lakhs?|crores?|cr\b))?"
TAX = r"(?:\s*(?:plus|\+)\s*(?:applicable\s+)?(?:taxes|GST))?"
LABEL = r"(?:joining|renewal|annual)"

# Matches "Joining/renewal membership fee: ₹1,000 plus applicable taxes"
FEE_RE = re.compile(
    rf"(?P<labels>{LABEL}(?:\s*(?:/|&|and|,)\s*{LABEL})*)"
    r"\s+(?:membership\s+)?(?:fees?|charges?)"
    r"(?:\s+(?:of|for)\s+(?:the\s+)?[\w+'’ .-]{0,60}?card)?"
    r"\s*(?:is|are|of|:|-|–|\|)?\s*"
    rf"(?P<value>{MONEY}{TAX}|nil\b|lifetime\s+free)",
    re.I,
)

# Field -> keywords matched against a line, or against the heading above it
TOPICS = {
    "benefits": (r"complimentary|welcome|milestone|voucher|discount|benefit|membership|surcharge waiver",
                 r"features?|benefits?|privileges"),
    "cashback": (r"cash\s?back|cashpoints?|valueback", r"cash\s?back"),
    "reward_points": (r"reward points?|cashpoints?|neucoins?|fuel\s?points?|intermiles|\bpoints\b",
                      r"reward"),
    "lounge_access": (r"lounge|priority pass", r"lounge"),
    "insurance": (r"insurance|air accident|accidental death|lost card liability|hospitali[sz]ation|"
                  r"personal accident|fire and burglary", r"insurance"),
    "transaction_limits": (r"(?:atm|withdrawal|shopping|purchase|pos|contactless|domestic|international|daily)"
                           r"\b.{0,60}limit|limit\b.{0,60}(?:atm|withdrawal|shopping|per day|daily)",
                           r"limits?"),
    "eligibility": (r"eligib|\bage\b.{0,40}\d{2}|net monthly income|annual income|\bITR\b|salaried|"
                    r"self[- ]employed", r"eligib|who can apply"),
    "other_charges": (r"finance charge|interest rate|late payment|cash advance|over\s?limit|foreign currency|"
                      r"mark-?up|redemption fee|replacement|re-?issu|surcharge|per month",
                      r"other (?:fees|charges)"),
}

NOISE = re.compile(r"^(apply( now| online)?|know more|read more|view (more|details)|click here.*|"
                   r"t&c apply|compare|explore.*|benefits:?|features:?)$", re.I)


JUNK = re.compile(r"click here|^go to\b|[a-z] > [a-z]|^note\s*:|to know more|steps to|^view your\b|check eligibility$", re.I)
AMOUNT = r"(?:₹|Rs\.?|INR)\s*[\d,]+|\d+(?:\.\d+)?\s*%|\blakh\b"


def clean(value):
    text = " ".join(str(value or "").replace("\u200b", "").split())
    return text or NA


def json_ld_lines(soup):
    """Return (heading, text) pairs from product descriptions and FAQ JSON-LD."""
    lines = []

    def walk(node):
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            kind = str(node.get("@type", ""))
            if kind == "Question":
                answer = node.get("acceptedAnswer") or {}
                if isinstance(answer, dict):
                    text = BeautifulSoup(str(answer.get("text", "")), "html.parser").get_text(" ")
                    lines.append((clean(node.get("name")), clean(text)))
            elif re.search("Product|CreditCard|FinancialProduct", kind) and node.get("description"):
                lines.append(("Description", clean(node["description"])))
            for child in node.values():
                if isinstance(child, (dict, list)):
                    walk(child)

    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            walk(json.loads(tag.string or ""))
        except (json.JSONDecodeError, TypeError):
            continue
    return lines


def page_lines(html):
    """Split a page into (nearest heading, line) pairs, skipping menus and footer."""
    soup = BeautifulSoup(html, "html.parser")
    structured = json_ld_lines(soup)

    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "svg", "select"]):
        tag.decompose()

    block_names = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr", "div"]
    lines, heading = [], ""

    for tag in soup.find_all(block_names):
        if tag.name == "tr":
            text = " | ".join(c.get_text(" ", strip=True) for c in tag.find_all(["td", "th"]))
        elif tag.find(block_names) or tag.find_parent(["li", "tr", "p"]):
            continue  # only the innermost blocks, so text is not repeated
        else:
            text = tag.get_text(" ", strip=True)

        text = clean(text)
        if text == NA or NOISE.match(text):
            continue
        if re.match(r"h[1-6]", tag.name):
            heading = text
        else:
            lines.append((heading, text))

    return lines + structured


def join_unique(values, max_items=12):
    seen, result = set(), []
    for value in values:
        key = re.sub(r"cards?\b|spends\b|[^a-z0-9]", lambda m: "spend" if m[0] == "spends" else "", value.lower())
        if key not in seen:
            seen.add(key)
            result.append(value)
    return " | ".join(result[:max_items]) or NA


def extract_fees(lines):
    fees = {"annual_fee": NA, "joining_fee": NA, "renewal_fee": NA}
    for _, text in lines:
        if "registration" in text.lower():
            continue
        for match in FEE_RE.finditer(text):
            for label in re.findall(LABEL, match["labels"], re.I):
                key = f"{label.lower()}_fee"
                if fees[key] == NA:
                    fees[key] = clean(match["value"])
    # The renewal fee is the yearly membership fee. Other "annual fee" mentions on a
    # page can belong to add-on memberships, so a stated renewal fee wins.
    if fees["renewal_fee"] != NA or fees["annual_fee"] == NA:
        fees["annual_fee"] = fees["renewal_fee"]

    waivers = [
        t for _, t in lines
        if re.search(r"waive|reversal|lifetime free|free (?:by|on|with)\b", t, re.I)
        and re.search(r"fee|membership|lifetime free", t, re.I)
        and re.search(r"spen[dt]|lifetime free", t, re.I)
        and not re.search(r"fuel|surcharge", t, re.I)
        and len(t) < 350
    ]
    fees["fee_waiver_condition"] = join_unique(waivers, 3)
    return fees


def useful(field, text):
    if field == "transaction_limits":
        return bool(re.search(AMOUNT, text, re.I)) and not re.search(r"cash\s?back|reward|redeem", text, re.I)
    if field == "other_charges":
        return bool(re.search(AMOUNT, text, re.I)) and not re.search(r"waiver|cashback", text, re.I)
    if field == "benefits":
        return not FEE_RE.search(text)
    return True


def extract_fields(lines):
    data = extract_fees(lines)
    for field, (line_words, heading_words) in TOPICS.items():
        matches = [
            text for heading, text in lines
            if 8 < len(text) < 400
            and not text.endswith("?")
            and not JUNK.search(text)
            and useful(field, text)
            and (re.search(line_words, text, re.I) or re.search(heading_words, heading, re.I))
        ]
        data[field] = join_unique(matches)
    return data


def detect_network(card_name, text=""):
    """Card name is reliable; page text is used only if it names exactly one network."""
    patterns = {"Visa": r"\bvisa\b(?!\s*(?:fee|on arrival))", "Mastercard": r"\bmaster\s?card\b",
                "RuPay": r"\brupay\b", "Diners Club": r"\bdiners\b"}
    for source in (card_name, text):
        found = [name for name, p in patterns.items() if re.search(p, source, re.I)]
        if found:
            return ", ".join(found) if source == card_name or len(found) == 1 else NA
    return NA


def meta_description(html):
    soup = BeautifulSoup(html, "html.parser")
    tag = soup.find("meta", attrs={"name": "description"})
    return clean(tag.get("content")) if tag else NA
