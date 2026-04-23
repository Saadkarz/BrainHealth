"""
iCliniq Medical Q&A Web Scraper - Selenium Version
====================================================
Uses Selenium for dynamic content and better extraction.

Extracted fields:
- context_question: Brief context of the patient's issue
- patient_question: Full patient question
- answer: Doctor's response
- speciality: Medical specialty (e.g., Neurology, Cardiology)
- category: Specific condition (e.g., Depression, Anxiety)

Requirements:
    pip install selenium webdriver-manager beautifulsoup4
"""

import os
import json
import time
import re
import random
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
BASE_URL = "https://www.icliniq.com"
OUTPUT_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\scraped_data"
MAX_QA_PER_CATEGORY = 50  # Limit per category
MAX_CATEGORIES_PER_SPECIALTY = 10  # Limit categories per specialty for testing
PAGE_LOAD_TIMEOUT = 15
SCROLL_PAUSE = 2

os.makedirs(OUTPUT_DIR, exist_ok=True)


def setup_driver():
    """Setup Chrome driver with appropriate options."""
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # Run in background
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    
    return driver


def scroll_to_load_content(driver, scroll_times=3):
    """Scroll down to load dynamic content."""
    for _ in range(scroll_times):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE)


def extract_specialties_and_conditions(driver):
    """
    Extract all medical specialties and their conditions.
    """
    url = f"{BASE_URL}/qa/medical-conditions"
    print(f"📡 Loading {url}...")
    
    try:
        driver.get(url)
        time.sleep(3)
        scroll_to_load_content(driver)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        specialties = {}
        
        # Find all specialty sections
        sections = soup.find_all('div', class_='section-bg-container')
        
        for section in sections:
            title_elem = section.find('h3', class_='condition-title')
            if title_elem:
                specialty_name = title_elem.get_text(strip=True)
                specialties[specialty_name] = []
                
                links = section.find_all('a', class_='condition-list')
                for link in links[:MAX_CATEGORIES_PER_SPECIALTY]:
                    href = link.get('href', '')
                    condition_name = link.get_text(strip=True)
                    if href.startswith('/qa/'):
                        specialties[specialty_name].append({
                            'name': condition_name,
                            'slug': href.replace('/qa/', ''),
                            'url': f"{BASE_URL}{href}"
                        })
        
        # Fallback parsing
        if not specialties:
            print("🔄 Using fallback parsing...")
            all_links = soup.find_all('a', href=re.compile(r'^/qa/[a-z0-9-]+$'))
            specialties['General'] = []
            for link in all_links:
                href = link.get('href', '')
                name = link.get_text(strip=True)
                if name and href and len(href) > 4:
                    specialties['General'].append({
                        'name': name,
                        'slug': href.replace('/qa/', ''),
                        'url': f"{BASE_URL}{href}"
                    })
        
        total = sum(len(v) for v in specialties.values())
        print(f"✅ Found {len(specialties)} specialties with {total} conditions")
        
        return specialties
        
    except Exception as e:
        print(f"❌ Error extracting specialties: {e}")
        return {}


def extract_qa_links_from_condition(driver, condition):
    """Extract all Q&A links from a condition page."""
    try:
        driver.get(condition['url'])
        time.sleep(2)
        scroll_to_load_content(driver, 2)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        qa_links = []
        
        # Look for Q&A links with the pattern /qa/condition-slug/question-slug
        condition_slug = condition['slug']
        pattern = rf'/qa/{re.escape(condition_slug)}/[a-z0-9-]+'
        
        links = soup.find_all('a', href=re.compile(pattern))
        
        for link in links:
            href = link.get('href', '')
            title = link.get('title', '') or link.get_text(strip=True)
            if href:
                qa_links.append({
                    'url': f"{BASE_URL}{href}" if href.startswith('/') else href,
                    'title': title[:200] if title else ''
                })
        
        # Remove duplicates
        seen = set()
        unique = []
        for item in qa_links:
            if item['url'] not in seen:
                seen.add(item['url'])
                unique.append(item)
        
        return unique[:MAX_QA_PER_CATEGORY]
        
    except Exception as e:
        print(f"⚠️ Error getting Q&A links from {condition['url']}: {e}")
        return []


def extract_single_qa(driver, qa_url, specialty, category):
    """Extract content from a single Q&A page."""
    try:
        driver.get(qa_url)
        time.sleep(2)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        # Initialize variables
        question_text = ""
        answer_text = ""
        doctor_name = ""
        doctor_specialty = ""
        
        # Method 1: Try to find structured data in JSON-LD
        scripts = soup.find_all('script', type='application/ld+json')
        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    if data.get('@type') == 'QAPage' or 'Question' in str(data.get('@type', '')):
                        if 'mainEntity' in data:
                            main = data['mainEntity']
                            question_text = main.get('text', '') or main.get('name', '')
                            if 'acceptedAnswer' in main:
                                answer_text = main['acceptedAnswer'].get('text', '')
            except:
                pass
        
        # Method 2: Extract from page content
        if not question_text:
            # Look for common patterns
            page_text = soup.get_text()
            
            # Find question (often starts with "Hello doctor")
            q_match = re.search(
                r'(Hello\s+doctor[\s\S]*?)(?:Answer|Doctor\'s\s+Response|Answered\s+by)',
                page_text, 
                re.IGNORECASE
            )
            if q_match:
                question_text = q_match.group(1).strip()
            
            # Find answer
            a_match = re.search(
                r'(?:Answer|Doctor\'s\s+Response|Hi,?\s*)([\s\S]*?)(?:Related\s+Questions|Was\s+this\s+answer|Similar\s+Questions|For\s+further\s+queries)',
                page_text,
                re.IGNORECASE
            )
            if a_match:
                answer_text = a_match.group(1).strip()
        
        # Method 3: Look for specific HTML elements
        if not question_text:
            # Try various selectors
            for selector in ['div.question-content', 'div.patient-query', '.qa-question', 'article p']:
                elem = soup.select_one(selector)
                if elem:
                    text = elem.get_text(strip=True)
                    if len(text) > 50:
                        question_text = text
                        break
        
        if not answer_text:
            for selector in ['div.answer-content', 'div.doctor-response', '.qa-answer', 'div.reply']:
                elem = soup.select_one(selector)
                if elem:
                    text = elem.get_text(strip=True)
                    if len(text) > 50:
                        answer_text = text
                        break
        
        # Extract doctor info
        doctor_link = soup.find('a', href=re.compile(r'/doctor/'))
        if doctor_link:
            doctor_name = doctor_link.get_text(strip=True)
            # Try to get doctor specialty from page
            doc_spec = soup.find(string=re.compile(r'Specialist|Speciality', re.I))
            if doc_spec:
                doctor_specialty = doc_spec.find_next().get_text(strip=True) if doc_spec.find_next() else ""
        
        # Clean texts
        question_text = clean_text(question_text)
        answer_text = clean_text(answer_text)
        
        # Skip if content is too short
        if len(question_text) < 50:
            return None
        
        # Generate context (first 2 sentences)
        context = generate_context(question_text)
        
        return {
            'context_question': context,
            'patient_question': question_text,
            'answer': answer_text,
            'doctor_name': doctor_name,
            'doctor_specialty': doctor_specialty or specialty,
            'speciality': specialty,
            'category': category,
            'source_url': qa_url,
            'scraped_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"⚠️ Error extracting from {qa_url}: {e}")
        return None


def clean_text(text):
    """Clean and normalize text."""
    if not text:
        return ""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove weird characters but keep punctuation
    text = re.sub(r'[^\w\s.,!?;:\'\"-()]', '', text)
    # Remove duplicate punctuation
    text = re.sub(r'([.,!?;:])\1+', r'\1', text)
    return text.strip()


def generate_context(question):
    """Generate a short context from the question."""
    if not question:
        return ""
    
    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+', question)
    
    # Take first 2 sentences that are meaningful
    context_sentences = []
    for sent in sentences:
        if len(sent) > 20:  # Skip very short sentences
            context_sentences.append(sent)
            if len(context_sentences) >= 2:
                break
    
    context = ' '.join(context_sentences)
    
    # Limit length
    if len(context) > 300:
        context = context[:297] + '...'
    
    return context


def scrape_condition(driver, condition, specialty_name):
    """Scrape all Q&A for a single condition."""
    print(f"    📋 {condition['name']}...")
    
    qa_links = extract_qa_links_from_condition(driver, condition)
    print(f"       Found {len(qa_links)} Q&A links")
    
    results = []
    for i, qa in enumerate(qa_links, 1):
        qa_data = extract_single_qa(driver, qa['url'], specialty_name, condition['name'])
        if qa_data:
            results.append(qa_data)
        
        # Progress indicator
        if i % 10 == 0:
            print(f"       Processed {i}/{len(qa_links)}")
        
        # Be nice to the server
        time.sleep(random.uniform(1, 2))
    
    return results


def save_specialty_data(specialty_name, data):
    """Save specialty data to JSON file."""
    safe_name = re.sub(r'[^\w\s-]', '', specialty_name).strip().replace(' ', '_')
    filepath = os.path.join(OUTPUT_DIR, f"{safe_name}.json")
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Saved {len(data)} items to {filepath}")
    return filepath


def create_combined_dataset(all_results):
    """Create a single combined dataset file."""
    combined = []
    for specialty, items in all_results.items():
        combined.extend(items)
    
    filepath = os.path.join(OUTPUT_DIR, "_combined_dataset.json")
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    
    print(f"\n📊 Combined dataset saved: {filepath}")
    print(f"   Total records: {len(combined)}")
    
    return combined


def create_summary_report(all_results):
    """Create a summary report."""
    summary = {
        'scraped_at': datetime.now().isoformat(),
        'source': 'icliniq.com',
        'total_qa_count': sum(len(v) for v in all_results.values()),
        'specialties': {}
    }
    
    for specialty, items in all_results.items():
        categories = {}
        for item in items:
            cat = item.get('category', 'Unknown')
            categories[cat] = categories.get(cat, 0) + 1
        
        summary['specialties'][specialty] = {
            'qa_count': len(items),
            'categories': categories
        }
    
    filepath = os.path.join(OUTPUT_DIR, "_scraping_summary.json")
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    return summary


def main():
    """Main scraping workflow."""
    print("="*60)
    print("🏥 iCliniq Medical Q&A Scraper (Selenium)")
    print("="*60)
    print(f"Output: {OUTPUT_DIR}")
    print(f"Max Q&A per category: {MAX_QA_PER_CATEGORY}")
    print(f"Max categories per specialty: {MAX_CATEGORIES_PER_SPECIALTY}")
    print()
    
    driver = None
    try:
        # Initialize driver
        print("🔧 Setting up browser...")
        driver = setup_driver()
        
        # Get all specialties and conditions
        specialties = extract_specialties_and_conditions(driver)
        
        if not specialties:
            print("❌ No specialties found!")
            return
        
        # Scrape each specialty
        all_results = {}
        
        for specialty_name, conditions in specialties.items():
            if not conditions:
                continue
            
            print(f"\n{'='*50}")
            print(f"📂 Specialty: {specialty_name}")
            print(f"   Conditions to scrape: {len(conditions)}")
            print(f"{'='*50}")
            
            specialty_data = []
            
            for condition in conditions:
                try:
                    qa_list = scrape_condition(driver, condition, specialty_name)
                    specialty_data.extend(qa_list)
                except Exception as e:
                    print(f"⚠️ Error with {condition['name']}: {e}")
                    continue
            
            if specialty_data:
                all_results[specialty_name] = specialty_data
                save_specialty_data(specialty_name, specialty_data)
        
        # Create combined dataset and summary
        if all_results:
            create_combined_dataset(all_results)
            summary = create_summary_report(all_results)
            
            print("\n" + "="*60)
            print("🎉 SCRAPING COMPLETE!")
            print("="*60)
            print(f"Total Q&As: {summary['total_qa_count']}")
            print(f"Specialties: {len(summary['specialties'])}")
        else:
            print("\n❌ No data was scraped.")
    
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        raise
    
    finally:
        if driver:
            driver.quit()
            print("\n🔒 Browser closed.")


if __name__ == "__main__":
    main()
