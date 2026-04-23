"""
iCliniq Cardiology Complete Scraper with PAGINATION
=====================================================
Scrapes ALL Q&A from ALL Cardiology categories.
Goes through ALL pages (?page=1, ?page=2, ?page=3...) for each category.

Output format:
{
    "id": 1,
    "url": "https://...",
    "context_question": "...",
    "patient_question": "...",
    "answer_doctor": "...",
    "category": "Chest Pain"
}
"""

import os
import json
import time
import random
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from html import unescape

# ==========================================
# CONFIGURATION
# ==========================================
BASE_URL = "https://www.icliniq.com"
OUTPUT_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\scraped_data"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "Cardiology_FULL.json")

CONFIG = {
    'delay_min': 0.5,
    'delay_max': 1.5,
    'timeout': 30,
    'max_pages_per_category': 100,  # Safety limit
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
}

os.makedirs(OUTPUT_DIR, exist_ok=True)


def clean_html(text):
    """Remove HTML tags and clean text."""
    if not text:
        return ""
    text = re.sub(r'<[^>]+>', ' ', text)
    text = unescape(text)
    text = re.sub(r'^["\']+', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def make_context(question, max_len=300):
    """Create short context from question."""
    if not question:
        return ""
    sentences = re.split(r'(?<=[.!?])\s+', question)
    context_parts = []
    for s in sentences:
        if len(s) > 15:
            context_parts.append(s)
            if len(context_parts) >= 2:
                break
    context = ' '.join(context_parts)
    if len(context) > max_len:
        context = context[:max_len-3] + '...'
    return context


class CardiologyScraper:
    """Complete scraper for Cardiology specialty with FULL PAGINATION."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.all_data = []
        self.id_counter = 1
        self.stats = {'pages': 0, 'qa': 0, 'errors': 0, 'categories': 0}
        self.seen_urls = set()
    
    def _fetch(self, url):
        """Fetch URL with retry."""
        time.sleep(random.uniform(CONFIG['delay_min'], CONFIG['delay_max']))
        
        for attempt in range(3):
            try:
                response = self.session.get(url, timeout=CONFIG['timeout'])
                response.raise_for_status()
                self.stats['pages'] += 1
                return response.text
            except Exception as e:
                if attempt == 2:
                    self.stats['errors'] += 1
                    return None
                time.sleep(2)
        return None
    
    def get_cardiology_categories(self):
        """Get ALL Cardiology categories from medical-conditions page."""
        print("📡 Fetching Cardiology categories...")
        html = self._fetch(f"{BASE_URL}/qa/medical-conditions")
        
        if not html:
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        categories = []
        
        sections = soup.find_all('div', class_='section-bg-container')
        
        for section in sections:
            title = section.find('h3', class_='condition-title')
            if title and 'Cardiology' in title.get_text():
                for link in section.find_all('a', class_='condition-list'):
                    href = link.get('href', '')
                    name = link.get_text(strip=True)
                    if href.startswith('/qa/') and name:
                        categories.append({
                            'name': name,
                            'slug': href.replace('/qa/', ''),
                            'url': f"{BASE_URL}{href}"
                        })
                break
        
        print(f"✅ Found {len(categories)} Cardiology categories")
        return categories
    
    def get_qa_urls_from_page(self, html):
        """Extract Q&A URLs from a category page."""
        urls = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # Find links to individual Q&A pages (format: /qa/category/question-slug)
        for a in soup.find_all('a', href=re.compile(r'/qa/[a-z0-9-]+/[a-z0-9-]+')):
            href = a.get('href', '')
            if href and not href.endswith('/qa/') and href.count('/') >= 3:
                full_url = f"{BASE_URL}{href}" if href.startswith('/') else href
                if full_url not in urls:
                    urls.append(full_url)
        
        return urls
    
    def has_next_page(self, html, current_page):
        """Check if there's a next page."""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Look for pagination links
        next_page = current_page + 1
        
        # Check for ?page=X links
        next_pattern = f'page={next_page}'
        for a in soup.find_all('a', href=re.compile(next_pattern)):
            return True
        
        # Check for pagination nav
        pagination = soup.find('nav', class_=re.compile(r'pagination'))
        if pagination:
            for a in pagination.find_all('a'):
                href = a.get('href', '')
                if f'page={next_page}' in href:
                    return True
        
        return False
    
    def scrape_all_pages_of_category(self, category):
        """Scrape ALL pages of a category (?page=1, ?page=2, etc.)"""
        category_urls = []
        page = 1
        
        while page <= CONFIG['max_pages_per_category']:
            # Build URL with page parameter
            if page == 1:
                url = category['url']
            else:
                url = f"{category['url']}?page={page}"
            
            html = self._fetch(url)
            if not html:
                break
            
            # Get Q&A URLs from this page
            page_urls = self.get_qa_urls_from_page(html)
            
            if not page_urls:
                # No Q&A on this page, we've reached the end
                break
            
            # Filter out already seen URLs
            new_urls = [u for u in page_urls if u not in self.seen_urls]
            
            if not new_urls:
                # All URLs already seen, likely at the end
                break
            
            category_urls.extend(new_urls)
            
            # Check if there's a next page
            if not self.has_next_page(html, page):
                break
            
            page += 1
        
        return category_urls, page
    
    def extract_qa_from_page(self, url, category_name):
        """Extract Q&A from individual question page using JSON-LD."""
        if url in self.seen_urls:
            return None
        self.seen_urls.add(url)
        
        html = self._fetch(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Find JSON-LD structured data
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                
                if data.get('@type') == 'QAPage' and 'mainEntity' in data:
                    main = data['mainEntity']
                    
                    # Get question text
                    question_text = main.get('text', '') or main.get('name', '')
                    question_text = clean_html(question_text)
                    
                    # Get answer text
                    answer = main.get('acceptedAnswer', {})
                    answer_text = clean_html(answer.get('text', '')) if answer else ""
                    
                    if len(question_text) > 30:
                        context = make_context(question_text)
                        
                        result = {
                            'id': self.id_counter,
                            'url': url,
                            'context_question': context,
                            'patient_question': question_text,
                            'answer_doctor': answer_text,
                            'category': category_name
                        }
                        
                        self.id_counter += 1
                        self.stats['qa'] += 1
                        return result
            except:
                continue
        
        return None
    
    def scrape_category(self, category):
        """Scrape ALL Q&A from a single category (all pages)."""
        print(f"\n  📋 {category['name']}...")
        
        # Get all Q&A URLs from ALL pages
        qa_urls, total_pages = self.scrape_all_pages_of_category(category)
        print(f"      📄 Scanned {total_pages} page(s), found {len(qa_urls)} Q&A URLs")
        
        if not qa_urls:
            print(f"      ⚠️ No Q&A found")
            return []
        
        category_data = []
        
        # Visit each Q&A page and extract data
        for i, url in enumerate(qa_urls, 1):
            data = self.extract_qa_from_page(url, category['name'])
            if data:
                category_data.append(data)
                self.all_data.append(data)
            
            # Progress update every 20 items
            if i % 20 == 0:
                print(f"      Progress: {i}/{len(qa_urls)} ({len(category_data)} extracted)")
        
        self.stats['categories'] += 1
        print(f"      ✅ Extracted {len(category_data)} Q&A from {category['name']}")
        return category_data
    
    def save_progress(self):
        """Save current progress to file."""
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.all_data, f, ensure_ascii=False, indent=2)
    
    def run(self):
        """Run the complete scraping process."""
        print("\n" + "="*60)
        print("🫀 iCliniq CARDIOLOGY Complete Scraper (WITH PAGINATION)")
        print("="*60)
        print(f"Output: {OUTPUT_FILE}")
        print()
        
        # Get all categories
        categories = self.get_cardiology_categories()
        
        if not categories:
            print("❌ No categories found!")
            return
        
        print(f"\n📂 Scraping {len(categories)} Cardiology categories (ALL PAGES)...")
        print("-"*60)
        
        # Scrape each category
        for i, cat in enumerate(categories, 1):
            print(f"\n[{i}/{len(categories)}]", end="")
            self.scrape_category(cat)
            
            # Save progress after each category
            self.save_progress()
            print(f"      💾 Progress saved ({len(self.all_data)} total Q&A)")
        
        # Final save
        self.save_progress()
        
        # Summary
        print("\n" + "="*60)
        print("✅ SCRAPING COMPLETE!")
        print("="*60)
        print(f"   Total Q&A extracted: {self.stats['qa']}")
        print(f"   Categories scraped: {self.stats['categories']}")
        print(f"   Pages fetched: {self.stats['pages']}")
        print(f"   Errors: {self.stats['errors']}")
        print(f"   Output file: {OUTPUT_FILE}")
        
        # Save summary
        categories_found = list(set(d['category'] for d in self.all_data))
        summary = {
            'scraped_at': datetime.now().isoformat(),
            'specialty': 'Cardiology',
            'total_qa': len(self.all_data),
            'categories_scraped': len(categories_found),
            'categories': categories_found,
            'qa_per_category': {cat: len([d for d in self.all_data if d['category'] == cat]) for cat in categories_found}
        }
        
        summary_file = os.path.join(OUTPUT_DIR, "Cardiology_summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        print(f"\n📊 Q&A per category:")
        for cat, count in sorted(summary['qa_per_category'].items(), key=lambda x: -x[1]):
            print(f"      {cat}: {count}")


def main():
    scraper = CardiologyScraper()
    scraper.run()


if __name__ == "__main__":
    main()
