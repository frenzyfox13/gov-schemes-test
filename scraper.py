import csv
import os
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup

URL = "https://www.msme.gov.in/offerings"
CSV_FILE = "schemes.csv"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def load_existing_keys(filepath):
    if not os.path.exists(filepath):
        return set()
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return {(row["title"].strip(), row["url"].strip()) for row in reader}


def fetch_msme_schemes():
    resp = requests.get(URL, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    items = []
    seen_in_run = set()

    for card in soup.select("div.views-row, article, .card"):
        title_el = card.select_one("h2, h3, h4, .views-field-title, a")
        if not title_el:
            continue
        title = " ".join(title_el.get_text(" ", strip=True).split())
        if len(title) < 5:
            continue

        link_el = card.select_one("a[href]")
        href = link_el["href"].strip() if link_el else URL
        if href.startswith("/"):
            href = "https://www.msme.gov.in" + href

        desc_el = card.select_one("p, .views-field-body")
        summary = " ".join(desc_el.get_text(" ", strip=True).split()) if desc_el else ""

        key = (title, href)
        if key not in seen_in_run:
            seen_in_run.add(key)
            items.append({
                "title": title,
                "summary": summary[:300],
                "url": href,
                "source": "Ministry of MSME",
            })

    return items


def main():
    existing_keys = load_existing_keys(CSV_FILE)
    fetched = fetch_msme_schemes()
    new_rows = [row for row in fetched if (row["title"], row["url"]) not in existing_keys]

    file_exists = os.path.exists(CSV_FILE)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    with open(CSV_FILE, "a", encoding="utf-8", newline="") as f:
        fieldnames = ["scraped_at", "title", "summary", "url", "source"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for row in new_rows:
            writer.writerow({"scraped_at": timestamp, **row})

    print(f"Fetched {len(fetched)} schemes, added {len(new_rows)} new rows.")


if __name__ == "__main__":
    main()
