"""
fix_article_titles.py
=====================
Fetches the real page title for each article_title link
in all *_FULL.json files, then updates the title field.

Uses requests + simple regex to grab <title> tag — fast, no Selenium.
Caches fetched titles to avoid duplicate requests.
"""

import os
import sys
import json
import re
import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding='utf-8')

SCRAPED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraped_data")
CACHE_FILE  = os.path.join(SCRAPED_DIR, "_title_cache.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

# ==========================================
# STEP 1: Collect all unique links
# ==========================================
def collect_all_links():
    links = set()
    for f in os.listdir(SCRAPED_DIR):
        if not f.endswith("_FULL.json"):
            continue
        path = os.path.join(SCRAPED_DIR, f)
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for item in data:
            arts = item.get("article_title", [])
            if isinstance(arts, list):
                for a in arts:
                    if isinstance(a, dict) and a.get("link"):
                        links.add(a["link"])
    return links


# ==========================================
# STEP 2: Fetch real title from page
# ==========================================
def fetch_title(url):
    """Fetch <h1> heading from a URL. Returns (url, title) or (url, None)."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        # Extract <h1> tag (the visible article heading)
        match = re.search(r'<h1[^>]*>(.*?)</h1>', resp.text, re.IGNORECASE | re.DOTALL)
        if match:
            title = re.sub(r'<[^>]+>', '', match.group(1)).strip()  # strip inner HTML tags
            return (url, title)
        return (url, None)
    except Exception:
        return (url, None)


def fetch_all_titles(links, cache, max_workers=10):
    """Fetch titles in parallel, skipping cached ones."""
    to_fetch = [l for l in links if l not in cache]
    print(f"  Cached: {len(cache)} | To fetch: {len(to_fetch)}")

    if not to_fetch:
        return cache

    done = 0
    total = len(to_fetch)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(fetch_title, url): url for url in to_fetch}
        for future in as_completed(futures):
            url, title = future.result()
            if title:
                cache[url] = title
            done += 1
            if done % 100 == 0 or done == total:
                print(f"  Fetched: {done}/{total} ({len(cache)} titles cached)")
                # Save cache periodically
                with open(CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False, indent=2)

    # Final cache save
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

    return cache


# ==========================================
# STEP 3: Update all JSON files
# ==========================================
def update_files(cache):
    for fname in sorted(os.listdir(SCRAPED_DIR)):
        if not fname.endswith("_FULL.json"):
            continue
        path = os.path.join(SCRAPED_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        updated = 0
        for item in data:
            arts = item.get("article_title", [])
            if isinstance(arts, list):
                for a in arts:
                    if isinstance(a, dict) and a.get("link"):
                        new_title = cache.get(a["link"])
                        if new_title and new_title != a.get("title"):
                            a["title"] = new_title
                            updated += 1

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        name = fname.replace("_FULL.json", "")
        print(f"  {name}: {updated} titles updated")


# ==========================================
# MAIN
# ==========================================
def main():
    print("=" * 60)
    print("  FIX ARTICLE TITLES")
    print("=" * 60)

    # Load cache
    cache = {}
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
        print(f"  Loaded cache: {len(cache)} titles")

    # Collect links
    print("\n  Collecting links...")
    all_links = collect_all_links()
    print(f"  Total unique links: {len(all_links)}")

    # Fetch titles
    print("\n  Fetching real titles...")
    cache = fetch_all_titles(all_links, cache, max_workers=15)
    print(f"  Total cached titles: {len(cache)}")

    # Update files
    print("\n  Updating JSON files...")
    update_files(cache)

    print(f"\n{'='*60}")
    print("  DONE!")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
