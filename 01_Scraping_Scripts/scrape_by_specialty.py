"""
scrape_by_specialty.py
======================
Scrapes Q&A from iCliniq specialty pages using Playwright.
Uses the same scroll trigger as the reference Playwright script.
"""

import os
import json
import time
import re
import random
import requests
from html import unescape
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

BASE_URL = "https://www.icliniq.com"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraped_data")
os.makedirs(OUTPUT_DIR, exist_ok=True)

SPECIALTIES = {
    "Pulmonology": "pulmonologist",
    "Radiodiagnosis": "radiodiagnosis-physician",
    "Radiotherapy": "radiotherapist",
    "Sonologist": "sonologist",
    "Spine Health": "spine-health-specialist",
    "Spine Surgery": "spine-surgeon",
    "Surgical Gastroenterology": "surgical-gastroenterologist",
}


def clean_html(text):
    if not text:
        return ""
    text = re.sub(r'<[^>]+>', ' ', text)
    text = unescape(text)
    text = re.sub(r'^["\']+'  , '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def make_context(question, max_len=300):
    if not question:
        return ""
    sentences = re.split(r'(?<=[.!?])\s+', question)
    parts = [s for s in sentences if len(s) > 15][:2]
    ctx = ' '.join(parts)
    return ctx[:max_len-3] + '...' if len(ctx) > max_len else ctx


def collect_links(page, max_links=800):
    """Scroll and collect Q&A links using Playwright (matches reference script)."""
    collected = set()
    previous_count = 0
    same_count = 0

    while True:
        # Use the exact selector from the reference Playwright script
        links = page.locator("a.text-lg.text-primary.font-medium").all()

        for link in links:
            href = link.get_attribute("href")
            if href:
                if href.startswith("/"):
                    href = BASE_URL + href
                collected.add(href)
                if len(collected) >= max_links:
                    return list(collected)[:max_links]

        current_count = len(collected)
        if current_count == previous_count:
            same_count += 1
        else:
            same_count = 0
            print(f".{current_count}", end="", flush=True)

        if same_count >= 5:
            break

        previous_count = current_count

        # Scroll trigger — same method as reference script
        try:
            target = page.locator("div.w-full.flex.h-20.justify-center.items-end").last
            target.scroll_into_view_if_needed()
        except:
            page.evaluate("window.scrollBy(0, 800)")

        time.sleep(2)

    return list(collected)[:max_links]


def extract_qa(url, session, specialty_name, id_counter):
    """Extract Q&A data from individual page."""
    try:
        time.sleep(0.3)
        resp = session.get(url, timeout=30)
        soup = BeautifulSoup(resp.text, 'html.parser')

        # Page H1 as question title
        h1 = soup.find('h1')
        question_title = h1.get_text(strip=True) if h1 else ""

        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                if data.get('@type') == 'QAPage' and 'mainEntity' in data:
                    main = data['mainEntity']
                    question_text = clean_html(main.get('text', '') or main.get('name', ''))
                    answer = main.get('acceptedAnswer', {})
                    answer_html = answer.get('text', '') if answer else ""
                    answer_text = clean_html(answer_html)

                    # Extract article links
                    article_links = []
                    ans_soup = BeautifulSoup(answer_html, 'html.parser')
                    for a in ans_soup.find_all('a', href=True):
                        href = a.get('href', '')
                        title = a.get_text(strip=True)
                        if href and title and len(title) > 3 and '/articles/' in href:
                            if href.startswith('/'):
                                href = f"{BASE_URL}{href}"
                            if not any(x['link'] == href for x in article_links):
                                article_links.append({'title': title, 'link': href})

                    if len(question_text) > 30:
                        return {
                            'id': id_counter,
                            'url': url,
                            'question': question_title,
                            'context_question': make_context(question_text),
                            'question_patient': question_text,
                            'answer_doctor': answer_text,
                            'specialty': specialty_name,
                            'article_title': article_links
                        }
            except:
                continue
    except:
        pass
    return None


def scrape_specialty(name, slug, browser_context):
    """Scrape one specialty."""
    safe_name = name.replace(' ', '_').replace('/', '_')
    output_file = os.path.join(OUTPUT_DIR, f"{safe_name}_FULL.json")

    # Skip if already done
    if os.path.exists(output_file):
        with open(output_file, 'r', encoding='utf-8') as f:
            existing = json.load(f)
        if len(existing) > 0:
            print(f"\n  [{name}] Already scraped ({len(existing)} items). Skipping.")
            return len(existing)

    print(f"\n{'='*60}")
    print(f"  SCRAPING: {name.upper()}")
    print(f"{'='*60}")

    page = browser_context.new_page()
    spec_url = f"{BASE_URL}/qa/specialities/{slug}"
    print(f"  Loading: {spec_url}")
    page.goto(spec_url, wait_until="networkidle")

    print(f"  Scrolling...", end="", flush=True)
    urls = collect_links(page, max_links=800)
    print(f" done! ({len(urls)} URLs)")
    page.close()

    if not urls:
        print("  No URLs. Skipping.")
        return 0

    # Extract Q&A
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    })

    all_data = []
    print(f"  Extracting Q&A...")

    for i, url in enumerate(urls, 1):
        result = extract_qa(url, session, name, i)
        if result:
            all_data.append(result)

        if i % 20 == 0:
            print(f"    {i}/{len(urls)} ({len(all_data)} extracted)")
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(all_data, f, ensure_ascii=False, indent=2)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    print(f"  Done: {len(all_data)} Q&A saved")
    return len(all_data)


def main():
    print("=" * 60)
    print("  iCliniq SPECIALTY SCRAPER (Playwright)")
    print(f"  Specialties: {len(SPECIALTIES)}")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        )

        total = 0
        for name, slug in SPECIALTIES.items():
            count = scrape_specialty(name, slug, context)
            total += count

        browser.close()

    print(f"\n{'='*60}")
    print(f"  ALL DONE! Total: {total} Q&A")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
