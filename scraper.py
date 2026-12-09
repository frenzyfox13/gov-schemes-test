import csv
import os
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = "https://www.msme.gov.in/offerings"
CSV_FILE = "schemes.csv"


def load_existing_keys(filepath):
    if not os.path.exists(filepath):
        return set()
    with open(filepath, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return {(row["title"].strip(), row["url"].strip()) for row in reader}


def fetch_msme_schemes():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page.goto(URL, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(3000)
        html = page.content()
        print("Page title:", page.title())
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    items = []
    seen = set()

    for p_tag in soup.find_all("p"):
        summary = " ".join(p_tag.get_text(" ", strip=True).split())
        if len(summary) < 60 or "cookies" in summary.lower():
            continue

        parent = p_tag.parent
        if not parent:
            continue

        heading = parent.find(["h2", "h3", "h4", "h5", "strong"])
        if not heading and parent.parent:
            heading = parent.parent.find(["h2", "h3", "h4", "h5", "strong"])
        if not heading:
            continue

        title = " ".join(heading.get_text(" ", strip=True).split())
        if len(title) < 5:
            continue

        link_el = parent.find("a", href=True) or (parent.parent.find("a", href=True) if parent.parent else None)
        href = link_el["href"].strip() if link_el else URL
        if href.startswith("/"):
            href = "https://www.msme.gov.in" + href

        key = (title, href)
        if key not in seen:
            seen.add(key)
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
