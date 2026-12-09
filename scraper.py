import csv
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup

RSS_URL = "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3"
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


def fetch_pib_updates():
    resp = requests.get(RSS_URL, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    items = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        raw_desc = (item.findtext("description") or "").strip()
        summary = " ".join(BeautifulSoup(raw_desc, "html.parser").get_text(" ", strip=True).split())

        if title and link:
            items.append({
                "title": title,
                "summary": summary[:300],
                "url": link,
                "source": "PIB India",
            })

    return items


def main():
    existing_keys = load_existing_keys(CSV_FILE)
    fetched = fetch_pib_updates()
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

    print(f"Fetched {len(fetched)} items, added {len(new_rows)} new rows.")


if __name__ == "__main__":
    main()
