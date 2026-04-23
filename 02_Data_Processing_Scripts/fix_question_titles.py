"""
fix_question_titles.py
======================
Adds the missing "question" field (page H1) to all *_FULL.json files.
The Playwright script captures h1 as the question title — our data is missing it.
This script fetches the H1 from each Q&A page URL and adds it.

Uses parallel requests + cache for speed.
"""

import os
import sys
import json
import re
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding='utf-8')

SCRAPED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraped_data")
CACHE_FILE  = os.path.join(SCRAPED_DIR, "_question_title_cache.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def collect_all_urls():
    urls = set()
    for f in os.listdir(SCRAPED_DIR):
        if not f.endswith("_FULL.json"):
            continue
        path = os.path.join(SCRAPED_DIR, f)
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for item in data:
            u = item.get("url", "")
            if u:
                urls.add(u)
    return urls


def fetch_h1(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        match = re.search(r'<h1[^>]*>(.*?)</h1>', resp.text, re.IGNORECASE | re.DOTALL)
        if match:
            title = re.sub(r'<[^>]+>', '', match.group(1)).strip()
            return (url, title)
        return (url, None)
    except Exception:
        return (url, None)


def fetch_all(urls, cache, max_workers=20):
    to_fetch = [u for u in urls if u not in cache]
    print(f"  Cached: {len(cache)} | To fetch: {len(to_fetch)}")

    if not to_fetch:
        return cache

    done = 0
    total = len(to_fetch)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(fetch_h1, url): url for url in to_fetch}
        for future in as_completed(futures):
            url, title = future.result()
            if title:
                cache[url] = title
            done += 1
            if done % 500 == 0 or done == total:
                print(f"  Fetched: {done}/{total} ({len(cache)} cached)")
                with open(CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False)

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)

    return cache


def update_files(cache):
    for fname in sorted(os.listdir(SCRAPED_DIR)):
        if not fname.endswith("_FULL.json"):
            continue
        path = os.path.join(SCRAPED_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        updated = 0
        for item in data:
            url = item.get("url", "")
            if url and url in cache:
                item["question"] = cache[url]
                updated += 1

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        name = fname.replace("_FULL.json", "")
        print(f"  {name}: {updated} question titles added")


def main():
    print("=" * 60)
    print("  ADD QUESTION TITLES (H1) TO SCRAPED DATA")
    print("=" * 60)

    cache = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
        print(f"  Loaded cache: {len(cache)} titles")

    print("\n  Collecting URLs...")
    all_urls = collect_all_urls()
    print(f"  Total unique URLs: {len(all_urls)}")

    print("\n  Fetching H1 titles...")
    cache = fetch_all(all_urls, cache, max_workers=20)
    print(f"  Total cached: {len(cache)}")

    print("\n  Updating JSON files...")
    update_files(cache)

    print(f"\n{'='*60}")
    print("  DONE!")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
