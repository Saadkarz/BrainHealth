"""
iCliniq Cardiology Scraper with SELENIUM (Infinite Scroll)
============================================================
Uses Selenium to scroll down and load ALL Q&A from each category.
The site uses infinite scroll - loads 10 Q&A at a time when scrolling.

Output format:
{
    "id": 1,
    "url": "https://...",
    "context_question": "...",
    "question_patient": "...",
    "answer_doctor": "...",
    "specialty": "Cardiology",
    "article_title": [
        {"title": "Article Title", "link": "https://..."},
        ...
    ]
}
"""

import os
import json
import time
import re
import requests
from datetime import datetime
from html import unescape
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ==========================================
# CONFIGURATION
# ==========================================
BASE_URL = "https://www.icliniq.com"
OUTPUT_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\scraped_data"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "Cardiology_FULL.json")

CONFIG = {
    'scroll_pause': 2.5,      # Seconds to wait after each full scroll
    'max_scrolls': 500,       # Max scrolls per category (safety limit)
    'request_delay': 0.3,     # Delay between individual page requests
    'no_change_limit': 8,     # Stop after X scrolls with no new content (more patient)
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


class CardiologySeleniumScraper:
    """Scraper using Selenium for infinite scroll pages."""
    
    def __init__(self):
        self.driver = None
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.all_data = []
        self.id_counter = 1
        self.seen_urls = set()
        self.stats = {'categories': 0, 'qa': 0, 'errors': 0}
    
    def setup_driver(self):
        """Initialize Chrome WebDriver."""
        print("🌐 Setting up Chrome WebDriver...")
        
        options = Options()
        options.add_argument('--headless')  # Run without GUI
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        print("✅ WebDriver ready")
    
    def close_driver(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
    
    def get_cardiology_categories(self):
        """Get all Cardiology categories."""
        print("📡 Fetching Cardiology categories...")
        
        response = self.session.get(f"{BASE_URL}/qa/medical-conditions", timeout=30)
        soup = BeautifulSoup(response.text, 'html.parser')
        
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
    
    def scroll_and_collect_urls(self, category_url):
        """Scroll down to load ALL Q&A and collect their URLs."""
        self.driver.get(category_url)
        time.sleep(4)  # Initial load
        
        collected_urls = set()
        last_count = 0
        no_change_count = 0
        scroll_count = 0
        
        print(f"        🔄 Scrolling...", end="", flush=True)
        
        while scroll_count < CONFIG['max_scrolls']:
            # Get current scroll height
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            # Scroll to bottom in steps for smoother loading
            current_position = self.driver.execute_script("return window.pageYOffset")
            target_position = last_height
            step = 500  # pixels per step
            
            while current_position < target_position:
                current_position += step
                self.driver.execute_script(f"window.scrollTo(0, {current_position});")
                time.sleep(0.2)  # Small pause between scroll steps
            
            # Final scroll to absolute bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(CONFIG['scroll_pause'])
            
            # Try clicking "Load More" or any loading button
            try:
                buttons = self.driver.find_elements(By.XPATH, 
                    "//button[contains(text(),'Load') or contains(text(),'More') or contains(text(),'Show') or contains(text(),'View')]")
                for btn in buttons:
                    try:
                        if btn.is_displayed():
                            btn.click()
                            time.sleep(2)
                    except:
                        pass
            except:
                pass
            
            # Collect all Q&A links
            links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/qa/"]')
            
            for link in links:
                try:
                    href = link.get_attribute('href')
                    # Match Q&A pages: /qa/category-slug/question-slug
                    if href and '/qa/' in href:
                        parts = href.replace('https://www.icliniq.com', '').split('/')
                        # Valid Q&A URL has format: /qa/category/question
                        if len(parts) >= 4 and parts[1] == 'qa' and len(parts[2]) > 0 and len(parts[3]) > 0:
                            # Exclude category-only URLs
                            if parts[3] not in ['', 'medical-conditions']:
                                collected_urls.add(href)
                except:
                    pass
            
            current_count = len(collected_urls)
            
            # Check new scroll height
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            
            # Print progress dot every 5 scrolls
            if scroll_count % 5 == 0:
                print(".", end="", flush=True)
            
            # Check if we got new URLs or page grew
            if current_count == last_count and new_height == last_height:
                no_change_count += 1
                if no_change_count >= CONFIG['no_change_limit']:
                    break
            else:
                no_change_count = 0
            
            last_count = current_count
            scroll_count += 1
        
        print(f" done! ({scroll_count} scrolls)")
        return list(collected_urls)
    
    def extract_article_links(self, html_text):
        """Extract article links from doctor's answer HTML."""
        if not html_text:
            return []
        
        articles = []
        soup = BeautifulSoup(html_text, 'html.parser')
        
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            title = link.get_text(strip=True)
            
            # Filter for icliniq articles (not Q&A pages or doctor profiles)
            if href and title and len(title) > 3:
                # Check if it's an article link
                if '/articles/' in href or (href.startswith('http') and 'icliniq.com' in href and '/qa/' not in href and '/doctor/' not in href):
                    # Make URL absolute if relative
                    if href.startswith('/'):
                        href = f"{BASE_URL}{href}"
                    
                    # Avoid duplicates
                    if not any(a['link'] == href for a in articles):
                        articles.append({
                            'title': title,
                            'link': href
                        })
        
        return articles
    
    def extract_qa_from_page(self, url, category_name):
        """Extract Q&A data from individual page using requests (faster)."""
        if url in self.seen_urls:
            return None
        self.seen_urls.add(url)
        
        try:
            time.sleep(CONFIG['request_delay'])
            response = self.session.get(url, timeout=30)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find JSON-LD
            for script in soup.find_all('script', type='application/ld+json'):
                try:
                    data = json.loads(script.string)
                    
                    if data.get('@type') == 'QAPage' and 'mainEntity' in data:
                        main = data['mainEntity']
                        
                        question_text = main.get('text', '') or main.get('name', '')
                        question_text = clean_html(question_text)
                        
                        answer = main.get('acceptedAnswer', {})
                        answer_html = answer.get('text', '') if answer else ""
                        answer_text = clean_html(answer_html)
                        
                        # Extract article links from the raw HTML answer
                        article_links = self.extract_article_links(answer_html)
                        
                        if len(question_text) > 30:
                            context = make_context(question_text)
                            
                            result = {
                                'id': self.id_counter,
                                'url': url,
                                'context_question': context,
                                'question_patient': question_text,
                                'answer_doctor': answer_text,
                                'specialty': 'Cardiology',
                                'article_title': article_links
                            }
                            
                            self.id_counter += 1
                            self.stats['qa'] += 1
                            return result
                except:
                    continue
        except Exception as e:
            self.stats['errors'] += 1
        
        return None
    
    def scrape_category(self, category):
        """Scrape all Q&A from a category using Selenium scroll."""
        print(f"\n  📋 {category['name']}...")
        
        # Use Selenium to scroll and collect all URLs
        print(f"      🔄 Scrolling to load all Q&A...")
        qa_urls = self.scroll_and_collect_urls(category['url'])
        print(f"      📄 Found {len(qa_urls)} Q&A URLs")
        
        if not qa_urls:
            print(f"      ⚠️ No Q&A found")
            return []
        
        # Extract data from each Q&A page
        category_data = []
        print(f"      📥 Extracting Q&A data...")
        
        for i, url in enumerate(qa_urls, 1):
            data = self.extract_qa_from_page(url, category['name'])
            if data:
                category_data.append(data)
                self.all_data.append(data)
            
            if i % 20 == 0:
                print(f"        Progress: {i}/{len(qa_urls)} ({len(category_data)} extracted)")
        
        self.stats['categories'] += 1
        print(f"      ✅ Extracted {len(category_data)} Q&A")
        return category_data
    
    def save_progress(self):
        """Save current progress."""
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.all_data, f, ensure_ascii=False, indent=2)
    
    def run(self):
        """Run the complete scraping process."""
        print("\n" + "="*65)
        print("🫀 iCliniq CARDIOLOGY Scraper (SELENIUM + Infinite Scroll)")
        print("="*65)
        print(f"Output: {OUTPUT_FILE}")
        print()
        
        try:
            self.setup_driver()
            
            # Get categories
            categories = self.get_cardiology_categories()
            
            if not categories:
                print("❌ No categories found!")
                return
            
            print(f"\n📂 Scraping {len(categories)} Cardiology categories...")
            print("-"*65)
            
            # Scrape each category
            for i, cat in enumerate(categories, 1):
                print(f"\n[{i}/{len(categories)}]", end="")
                self.scrape_category(cat)
                
                # Save after each category
                self.save_progress()
                print(f"      💾 Saved ({len(self.all_data)} total Q&A)")
            
            # Final save
            self.save_progress()
            
            # Summary
            print("\n" + "="*65)
            print("✅ SCRAPING COMPLETE!")
            print("="*65)
            print(f"   Total Q&A extracted: {self.stats['qa']}")
            print(f"   Categories scraped: {self.stats['categories']}")
            print(f"   Errors: {self.stats['errors']}")
            print(f"   Output file: {OUTPUT_FILE}")
            
            # Save detailed summary
            summary = {
                'scraped_at': datetime.now().isoformat(),
                'specialty': 'Cardiology',
                'total_qa': len(self.all_data),
                'categories_scraped': self.stats['categories'],
            }
            
            summary_file = os.path.join(OUTPUT_DIR, "Cardiology_summary.json")
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            
            print(f"\n📊 Summary saved to: {summary_file}")
        
        finally:
            self.close_driver()


def main():
    scraper = CardiologySeleniumScraper()
    scraper.run()


if __name__ == "__main__":
    main()
