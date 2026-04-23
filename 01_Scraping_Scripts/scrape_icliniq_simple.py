"""
iCliniq Simple Scraper - Lightweight Version
==============================================
A simpler, lightweight scraper for icliniq.com medical Q&A data.

Usage:
    python scrape_icliniq_simple.py

Output format (JSON):
    {
        "context_question": "Brief context...",
        "patient_question": "Full patient question...",
        "answer": "Doctor's response...",
        "speciality": "Neurology",
        "category": "Depression"
    }

Requirements:
    pip install requests beautifulsoup4
"""

import os
import json
import time
import random
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# ==========================================
# CONFIGURATION
# ==========================================
BASE_URL = "https://www.icliniq.com"
OUTPUT_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\scraped_data"

# Scraping limits (adjust as needed)
CONFIG = {
    'max_specialties': 5,       # Number of specialties to scrape (set to None for all)
    'max_categories': 5,        # Categories per specialty
    'max_qa': 20,               # Q&A per category
    'delay_min': 1.0,           # Min delay between requests
    'delay_max': 3.0,           # Max delay between requests
    'timeout': 30,              # Request timeout
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
}

os.makedirs(OUTPUT_DIR, exist_ok=True)


class ICliniqScraper:
    """Simple scraper for iCliniq medical Q&A."""
    
    def __init__(self, config=None):
        self.config = config or CONFIG
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.stats = {'pages_scraped': 0, 'qa_extracted': 0, 'errors': 0}
    
    def _fetch(self, url):
        """Fetch a URL with retry and delay."""
        time.sleep(random.uniform(self.config['delay_min'], self.config['delay_max']))
        
        for attempt in range(3):
            try:
                response = self.session.get(url, timeout=self.config['timeout'])
                response.raise_for_status()
                self.stats['pages_scraped'] += 1
                return response.text
            except Exception as e:
                if attempt == 2:
                    print(f"  ⚠️ Failed: {url} - {e}")
                    self.stats['errors'] += 1
                    return None
                time.sleep(3)
        return None
    
    def get_specialties(self):
        """Get all medical specialties and their conditions."""
        print("📡 Fetching medical conditions...")
        html = self._fetch(f"{BASE_URL}/qa/medical-conditions")
        
        if not html:
            return {}
        
        soup = BeautifulSoup(html, 'html.parser')
        specialties = {}
        
        # Find specialty sections
        sections = soup.find_all('div', class_='section-bg-container')
        
        for section in sections:
            title = section.find('h3', class_='condition-title')
            if not title:
                continue
            
            specialty_name = title.get_text(strip=True)
            conditions = []
            
            for link in section.find_all('a', class_='condition-list'):
                href = link.get('href', '')
                name = link.get_text(strip=True)
                if href.startswith('/qa/') and name:
                    conditions.append({
                        'name': name,
                        'slug': href.replace('/qa/', ''),
                        'url': f"{BASE_URL}{href}"
                    })
            
            if conditions:
                # Limit categories per specialty
                max_cat = self.config['max_categories']
                specialties[specialty_name] = conditions[:max_cat] if max_cat else conditions
        
        # Limit specialties
        max_spec = self.config['max_specialties']
        if max_spec:
            specialties = dict(list(specialties.items())[:max_spec])
        
        print(f"✅ Found {len(specialties)} specialties")
        return specialties
    
    def get_qa_links(self, condition):
        """Get Q&A links from a condition page."""
        html = self._fetch(condition['url'])
        if not html:
            return []
        
        soup = BeautifulSoup(html, 'html.parser')
        links = []
        
        # Find Q&A links
        slug = condition['slug']
        for a in soup.find_all('a', href=re.compile(rf'/qa/{re.escape(slug)}/[a-z0-9-]+')):
            href = a.get('href', '')
            if href:
                url = f"{BASE_URL}{href}" if href.startswith('/') else href
                if url not in [l['url'] for l in links]:
                    links.append({
                        'url': url,
                        'title': a.get_text(strip=True)[:100]
                    })
        
        max_qa = self.config['max_qa']
        return links[:max_qa] if max_qa else links
    
    def extract_qa(self, url, specialty, category):
        """Extract Q&A content from a single page."""
        html = self._fetch(url)
        if not html:
            return None
        
        soup = BeautifulSoup(html, 'html.parser')
        text = soup.get_text()
        
        # Extract question
        question = ""
        q_match = re.search(
            r'(Hello\s+doctor[\s\S]{50,}?)(?=Answer|Doctor|Answered|$)',
            text, re.IGNORECASE
        )
        if q_match:
            question = q_match.group(1).strip()
        
        # Extract answer
        answer = ""
        a_match = re.search(
            r'(?:Answer|Hi,|Hello,)([\s\S]{50,}?)(?=Related|Similar|Was this|For further|$)',
            text, re.IGNORECASE
        )
        if a_match:
            answer = a_match.group(1).strip()
        
        # Clean texts
        question = self._clean(question)
        answer = self._clean(answer)
        
        if len(question) < 50:
            return None
        
        # Generate context (first 2 sentences)
        context = self._make_context(question)
        
        self.stats['qa_extracted'] += 1
        
        return {
            'context_question': context,
            'patient_question': question,
            'answer': answer,
            'speciality': specialty,
            'category': category,
            'source_url': url
        }
    
    def _clean(self, text):
        """Clean text."""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\w\s.,!?;:\'\"-]', '', text)
        return text.strip()
    
    def _make_context(self, question):
        """Create context from question."""
        sentences = re.split(r'(?<=[.!?])\s+', question)
        context = ' '.join(s for s in sentences[:2] if len(s) > 20)
        return context[:300] + '...' if len(context) > 300 else context
    
    def scrape(self):
        """Main scraping method."""
        print("\n" + "="*50)
        print("🏥 iCliniq Medical Q&A Scraper")
        print("="*50)
        
        specialties = self.get_specialties()
        if not specialties:
            print("❌ No data found!")
            return {}
        
        results = {}
        
        for specialty_name, conditions in specialties.items():
            print(f"\n📂 {specialty_name} ({len(conditions)} conditions)")
            specialty_data = []
            
            for cond in conditions:
                print(f"  📋 {cond['name']}...", end=" ")
                
                qa_links = self.get_qa_links(cond)
                print(f"({len(qa_links)} Q&A)")
                
                for qa in qa_links:
                    data = self.extract_qa(qa['url'], specialty_name, cond['name'])
                    if data:
                        specialty_data.append(data)
            
            if specialty_data:
                results[specialty_name] = specialty_data
                self._save(specialty_name, specialty_data)
        
        # Save combined dataset
        self._save_combined(results)
        
        print("\n" + "="*50)
        print("✅ DONE!")
        print(f"   Pages scraped: {self.stats['pages_scraped']}")
        print(f"   Q&A extracted: {self.stats['qa_extracted']}")
        print(f"   Errors: {self.stats['errors']}")
        print(f"   Output: {OUTPUT_DIR}")
        
        return results
    
    def _save(self, name, data):
        """Save data to JSON file."""
        safe = re.sub(r'[^\w-]', '_', name)
        path = os.path.join(OUTPUT_DIR, f"{safe}.json")
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"  💾 Saved: {safe}.json ({len(data)} items)")
    
    def _save_combined(self, results):
        """Save combined dataset."""
        all_data = []
        for items in results.values():
            all_data.extend(items)
        
        path = os.path.join(OUTPUT_DIR, "_all_data.json")
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        
        # Summary
        summary = {
            'scraped_at': datetime.now().isoformat(),
            'total_qa': len(all_data),
            'specialties': {k: len(v) for k, v in results.items()},
            'config': self.config
        }
        
        summary_path = os.path.join(OUTPUT_DIR, "_summary.json")
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)


def main():
    """Run the scraper."""
    scraper = ICliniqScraper()
    scraper.scrape()


if __name__ == "__main__":
    main()
