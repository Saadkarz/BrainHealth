"""
iCliniq Specialties Scraper with SELENIUM (Infinite Scroll)
==========================================================================
Uses Selenium to scroll down and load ALL Q&A from specific condition categories.
Supports multiple specialties.

Output format:
{
    "id": 1,
    "url": "https://...",
    "context_question": "...",
    "question_patient": "...",
    "answer_doctor": "...",
    "specialty": "Dermatology",
    "article_title": [{"title": "...", "link": "https://..."}]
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
from webdriver_manager.chrome import ChromeDriverManager

# ==========================================
# CONFIGURATION
# ==========================================
BASE_URL = "https://www.icliniq.com"
OUTPUT_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\scraped_data"

CONFIG = {
    'scroll_pause': 2.5,
    'max_scrolls': 500,
    'request_delay': 0.3,
    'no_change_limit': 8,
}

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Define categories to scrape for each specialty. 
# You can add or remove terms based on exactly what URLs exist on icliniq.com/qa/<term>
SPECIALTIES_TO_SCRAPE = {
    "Endocrinology": [
        'hypothyroidism', 'hair-loss', 'thyroid-stimulating-hormone-tsh-level', 'blood-pressure', 'numbness', 'weight-gain', 'obesity', 'hairfall', 'hormonal-changes', 'hyperthyroidism', 'thyroid-function-test', 'thyroid', 'homeopathy', 'levothyroxine', 'type-2-diabetes-mellitus', 'high-creatinine-levels', 'menopause', 'fine-needle-aspiration-cytology-fnac', 'hiv-counseling', 'thyronorm', 'hashimoto-s-thyroiditis', 'benign-growth', 'forgetfulness', 't3-and-t4-levels', 'thyroxine', 'build-muscle', 'facial-hair', 'thyroid-nodules', 'testosterone-level', 'thyroid-disorders', 'puberty', 'routine-health-checkup', 'high-hs-crp', 'growth-hormone', 'proteinuria', 'subclinical-hypothyroidism', 'hirsutism', 'dexamethasone', 'fitness', 'glycated-hemoglobin', 'dark-underarms', 'low-calorie-food', 'human-growth-hormone', 'water-retention', 'testosterone-supplement', 'total-thyroidectomy', 'acute-leg-pain', 'unwanted-hair', 'osteopenia', 'hashimoto-s-disease', 'gastroparesis', 'vitamin-b12-injection', 'dry-hair', 'hypogonadotropic-hypogonadism', 'blood-urea-nitrogen', 'tridot-test', 'free-t4', 'bone-age', 'dual-energy-x-ray-absorptiometry-dexa-scan', 'short-stature', 'transient-ischemic-attack', 'anabolic-steroids', 'thyroid-pills', 'breast-growth', 'multinodular-goitre', 'precocious-puberty', 'lipoprotein', 'dehydroepiandrosterone-sulfate-dheas', 'hormonal-profile', 'sugar-level-variation', 'subclinical-hyperthyroidism', 'flecainide', 'klinefelter-syndrome', 'insulin-glargine'
    ],
    "Dentistry": [
        'root-canal-treatment', 'lump', 'tooth-extraction', 'dental-braces', 'dental-caries', 'tooth-pain', 'wisdom-teeth', 'bad-breath', 'jaw-pain', 'oral-hygiene-maintenance', 'blisters', 'oral-ulcer', 'dental-scaling', 'deviated-nasal-septum', 'bleeding-gums', 'dental-fillings', 'vitamin-c', 'post-extraction-complication', 'gastroesophageal-reflux-disease', 'impacted-tooth', 'dental-retainer', 'sensitive-teeth', 'dry-socket', 'light-amplification-by-stimulated-emission-of-radiation-laser', 'crowns', 'ofloxacin', 'halitosis', 'candidiasis', 'pericoronitis', 'dental-implant', 'invisalign', 'dental-abscess', 'gum-pain', 'saline-gargling', 'genetic-inheritance', 'gingivitis', 'loose-teeth', 'aphthous-ulcer', 'tooth-eruption', 'periodontitis', 'root-canal-treatment-rct', 'tooth-filling', 'receding-gums', 'chipped-tooth', 'stained-teeth', 'mouthwash', 'dental-infections', 'pulpitis', 'aceclofenac', 'tongue-disorders', 'triamcinolone', 'gum-disease', 'dental-trauma', 'dental-veneer', 'temporomandibular-joint-disorder', 'root-canal-failure', 'teeth-alignment', 'tooth-fracture', 'milk-teeth', 'malocclusion', 'oral-health', 'gum-infection', 'teeth-whitening', 'jaw-clicking', 'composite-dental-filling', 'calculus', 'saline-water-mouth-rinses', 'bone-graft', 'gum-abscess', 'sharp-cusp-tips', 'food-impaction', 'denture', 'protruded-teeth', 'crowded-teeth', 'temporary-filling', 'orthopantomagram-opg', 'sedation', 'gap-in-front-teeth', 'spacing-in-between-the-teeth', 'overbite', 'missing-teeth', 'gingival-problems', 'regular-brushing', 'mouth-breathing', 'extraction-site-infection', 'dental-plaque', 'dental-bleaching', 'sore-tongue', 'cheek-bite', 'periapical-abscess', 'chemical-allergy', 'brushing-habit', 'cracked-tooth', 'postoperative-complication', 'pyogenic-granuloma', 'dislodged-tooth-crown', 'midline-diastema', 'deep-scaling', 'permanent-teeth', 'crown-replacement', 'dental-cyst', 'improper-brushing-habits', 'nervousness', 'milk-teeth-extraction', 'leukoplakia', 'ceramic-crown', 'excess-saliva', 'clenching-of-jaws', 'retained-milk-teeth', 'dental-floss', 'painful-bumps', 'post-extraction-instructions', 'periodontal-gum-disease', 'fluorosis', 'discolored-teeth', 'salivary-gland-tumor', 'salivary-gland-infection', 'veneers', 'periodontal-pockets', 'gingival-recession', 'cbct-cone-beam-computed-tomography-scan', 'chlorhexidine-cchx', 'deposits-on-teeth', 'penicillin', 'enamel-demineralization', 'soft-toothbrush', 'post-and-core', 'home-remedies', 'root-stumps', 'intensive-brushing-habit', 'changes-in-taste', 'enamel-hypoplasia', 'supernumerary-teeth', 'bony-spurs', 'jaw-surgery', 'frenectomy', 'von-willebrand-disease', 'fixed-partial-denture', 'ranula', 'deep-restoration', 'toothbrush', 'white-lesions', 'teeth', 'carious-lesions', 'ceramic-bridge-and-crown', 'apical-periodontitis', 'retrognathic-mandible', 'oro-antral-communication', 'post-extraction-bleeding', 'tongue-thrusting', 'orthodontist', 'orthodontic-treatment', 'temporary-crown', 'crossbite', 'open-bite', 'dislocated-jaw', 'wire-braces', 'deep-bite'
    ]
}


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


class SpecialtySeleniumScraper:
    """Scraper for Medical Specialties using Selenium."""
    
    def __init__(self, specialty, categories):
        self.specialty = specialty
        self.categories = categories
        # Replace spaces and `/` with `_` to avoid FileNotFoundError
        safe_name = specialty.replace(' ', '_').replace('/', '_')
        self.output_file = os.path.join(OUTPUT_DIR, f"{safe_name}_FULL.json")
        
        self.driver = None
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.all_data = []
        self.id_counter = 1
        self.seen_urls = set()
        self.stats = {'categories': 0, 'qa': 0, 'errors': 0, 'skipped': 0}
    
    def setup_driver(self):
        """Initialize Chrome WebDriver."""
        print(f"Setting up Chrome WebDriver for {self.specialty}...")
        
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        print("WebDriver ready")
    
    def close_driver(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
    
    def scroll_and_collect_urls(self, category_url):
        """Scroll down to load ALL Q&A and collect their URLs."""
        try:
            self.driver.get(category_url)
            time.sleep(4)
        except Exception as e:
            print(f"Failed to load page: {e}")
            return []
        
        collected_urls = set()
        last_count = 0
        no_change_count = 0
        scroll_count = 0
        
        print(f"        Scrolling...", end="", flush=True)
        
        while scroll_count < CONFIG['max_scrolls']:
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            current_position = self.driver.execute_script("return window.pageYOffset")
            target_position = last_height
            step = 500
            
            while current_position < target_position:
                current_position += step
                self.driver.execute_script(f"window.scrollTo(0, {current_position});")
                time.sleep(0.2)
            
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(CONFIG['scroll_pause'])
            
            try:
                buttons = self.driver.find_elements(By.XPATH, 
                    "//button[contains(text(),'Load') or contains(text(),'More') or contains(text(),'Show')]")
                for btn in buttons:
                    try:
                        if btn.is_displayed():
                            btn.click()
                            time.sleep(2)
                    except:
                        pass
            except:
                pass
            
            links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/qa/"]')
            
            for link in links:
                try:
                    href = link.get_attribute('href')
                    if href and '/qa/' in href:
                        parts = href.replace('https://www.icliniq.com', '').split('/')
                        if len(parts) >= 4 and parts[1] == 'qa' and len(parts[2]) > 0 and len(parts[3]) > 0:
                            if parts[3] not in ['', 'medical-conditions']:
                                collected_urls.add(href)
                except:
                    pass
            
            current_count = len(collected_urls)
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            
            if scroll_count % 5 == 0:
                print(".", end="", flush=True)
            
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
            
            if href and title and len(title) > 3:
                if '/articles/' in href or (href.startswith('http') and 'icliniq.com' in href and '/qa/' not in href and '/doctor/' not in href):
                    if href.startswith('/'):
                        href = f"{BASE_URL}{href}"
                    
                    if not any(a['link'] == href for a in articles):
                        articles.append({'title': title, 'link': href})
        
        return articles
    
    def extract_qa_from_page(self, url, category_name):
        """Extract Q&A data from individual page."""
        if url in self.seen_urls:
            return None
        self.seen_urls.add(url)
        
        try:
            time.sleep(CONFIG['request_delay'])
            response = self.session.get(url, timeout=30)
            soup = BeautifulSoup(response.text, 'html.parser')
            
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
                        
                        article_links = self.extract_article_links(answer_html)
                        
                        if len(question_text) > 30:
                            context = make_context(question_text)
                            
                            result = {
                                'id': self.id_counter,
                                'url': url,
                                'context_question': context,
                                'question_patient': question_text,
                                'answer_doctor': answer_text,
                                'specialty': self.specialty,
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
    
    def scrape_category(self, category_slug):
        """Scrape all Q&A from a category."""
        category_url = f"{BASE_URL}/qa/{category_slug}"
        category_name = category_slug.replace('-', ' ').title()
        
        print(f"\n  [{category_name}]...")
        
        # Scroll and collect URLs
        qa_urls = self.scroll_and_collect_urls(category_url)
        print(f"      Found {len(qa_urls)} Q&A URLs")
        
        if not qa_urls:
            print(f"      No Q&A found (skipping)")
            self.stats['skipped'] += 1
            return []
        
        # Extract data
        category_data = []
        print(f"      Extracting Q&A data...")
        
        for i, url in enumerate(qa_urls, 1):
            data = self.extract_qa_from_page(url, category_name)
            if data:
                category_data.append(data)
                self.all_data.append(data)
            
            if i % 20 == 0:
                print(f"        Progress: {i}/{len(qa_urls)} ({len(category_data)} extracted)")
        
        self.stats['categories'] += 1
        print(f"      Extracted {len(category_data)} Q&A")
        return category_data
    
    def save_progress(self):
        """Save current progress."""
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(self.all_data, f, ensure_ascii=False, indent=2)
    
    def run(self):
        """Run the complete scraping process."""
        print("\n" + "="*70)
        print(f"iCliniq SPECIALTY SCRAPER: {self.specialty.upper()}")
        print("="*70)
        print(f"Output: {self.output_file}")
        print(f"Categories to scrape: {len(self.categories)}")
        print()
        
        try:
            self.setup_driver()
            
            print(f"\nScraping {len(self.categories)} categories...")
            print("-"*70)
            
            for i, cat_slug in enumerate(self.categories, 1):
                print(f"\n[{i}/{len(self.categories)}]", end="")
                self.scrape_category(cat_slug)
                
                self.save_progress()
                print(f"      Saved ({len(self.all_data)} total Q&A for {self.specialty})")
            
            self.save_progress()
            
            print("\n" + "="*70)
            print(f"SCRAPING COMPLETE FOR {self.specialty.upper()}!")
            print("="*70)
            print(f"   Total Q&A extracted: {self.stats['qa']}")
            print(f"   Categories scraped: {self.stats['categories']}")
            print(f"   Out of: {len(self.categories)}")
            
            summary = {
                'scraped_at': datetime.now().isoformat(),
                'specialty': self.specialty,
                'total_qa': len(self.all_data),
                'categories_scraped': self.stats['categories'],
                'categories_skipped': self.stats['skipped'],
                'errors': self.stats['errors']
            }
            
            safe_name = self.specialty.replace(' ', '_').replace('/', '_')
            summary_file = os.path.join(OUTPUT_DIR, f"{safe_name}_summary.json")
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            
        finally:
            self.close_driver()


def main():
    print("Available Specialties to Scrape:")
    for spec in SPECIALTIES_TO_SCRAPE.keys():
        print(f" - {spec} (Contains {len(SPECIALTIES_TO_SCRAPE[spec])} disease categories)")
        
    print("\nStarting sequential scraping for all defined specialties...\n")
    
    for specialty, categories in SPECIALTIES_TO_SCRAPE.items():
        scraper = SpecialtySeleniumScraper(specialty, categories)
        scraper.run()
        print("\n" + "*"*80 + "\n")


if __name__ == "__main__":
    main()
