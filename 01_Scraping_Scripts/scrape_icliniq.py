"""
iCliniq Medical Q&A Web Scraper
================================
This script scrapes medical questions and answers from icliniq.com
Extracts: context_question, patient_question, answer, speciality, category

Author: Medical Data Pipeline
"""

import os
import json
import time
import random
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
BASE_URL = "https://www.icliniq.com"
OUTPUT_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\scraped_data"
MAX_QA_PER_CATEGORY = 100  # Limit per category to avoid overloading
REQUEST_DELAY = (1, 3)  # Random delay between requests (min, max) seconds
MAX_RETRIES = 3
TIMEOUT = 30

# Headers to mimic a real browser
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}

# Create output directory
os.makedirs(OUTPUT_DIR, exist_ok=True)


def get_session():
    """Create a requests session with retry logic."""
    session = requests.Session()
    session.headers.update(HEADERS)
    return session


def fetch_page(session, url, retries=MAX_RETRIES):
    """Fetch a page with retry logic and delay."""
    for attempt in range(retries):
        try:
            time.sleep(random.uniform(*REQUEST_DELAY))
            response = session.get(url, timeout=TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"⚠️ Attempt {attempt + 1}/{retries} failed for {url}: {e}")
            if attempt < retries - 1:
                time.sleep(5 * (attempt + 1))
            else:
                print(f"❌ Failed to fetch {url} after {retries} attempts")
                return None
    return None


def extract_specialties_and_conditions():
    """
    Extract all medical specialties and their conditions from the main page.
    Returns: dict with speciality as key and list of condition URLs as value
    """
    session = get_session()
    url = f"{BASE_URL}/qa/medical-conditions"
    
    print(f"📡 Fetching medical conditions from {url}...")
    html = fetch_page(session, url)
    
    if not html:
        print("❌ Failed to fetch medical conditions page")
        return {}
    
    soup = BeautifulSoup(html, 'html.parser')
    specialties = {}
    current_specialty = None
    
    # Find all specialty sections
    # The page structure has h3 tags for specialties and links for conditions
    sections = soup.find_all('div', class_='section-bg-container')
    
    for section in sections:
        # Find the specialty title
        title_elem = section.find('h3', class_='condition-title')
        if title_elem:
            current_specialty = title_elem.get_text(strip=True)
            specialties[current_specialty] = []
            
            # Find all condition links in this section
            links = section.find_all('a', class_='condition-list')
            for link in links:
                href = link.get('href', '')
                if href.startswith('/qa/'):
                    condition_name = link.get_text(strip=True)
                    condition_url = urljoin(BASE_URL, href)
                    specialties[current_specialty].append({
                        'name': condition_name,
                        'url': condition_url
                    })
    
    # If structure is different, try alternative parsing
    if not specialties:
        print("🔄 Trying alternative parsing method...")
        # Look for any qa links
        all_links = soup.find_all('a', href=re.compile(r'^/qa/[a-z-]+$'))
        specialties['General'] = []
        for link in all_links:
            href = link.get('href', '')
            condition_name = link.get_text(strip=True)
            if condition_name and href:
                specialties['General'].append({
                    'name': condition_name,
                    'url': urljoin(BASE_URL, href)
                })
    
    total_conditions = sum(len(v) for v in specialties.values())
    print(f"✅ Found {len(specialties)} specialties with {total_conditions} conditions total")
    
    return specialties


def extract_qa_list_from_condition(session, condition_url, condition_name, specialty):
    """
    Extract list of Q&A URLs from a condition page.
    """
    html = fetch_page(session, condition_url)
    if not html:
        return []
    
    soup = BeautifulSoup(html, 'html.parser')
    qa_items = []
    
    # Try to find Q&A links - they typically have URLs like /qa/category/question-slug
    qa_links = soup.find_all('a', href=re.compile(rf'^/qa/{re.escape(condition_name.lower().replace(" ", "-"))}/'))
    
    # Alternative: find all links that might be Q&A
    if not qa_links:
        qa_links = soup.find_all('a', href=re.compile(r'^/qa/[a-z-]+/[a-z0-9-]+'))
    
    for link in qa_links[:MAX_QA_PER_CATEGORY]:
        href = link.get('href', '')
        title = link.get('title', '') or link.get_text(strip=True)
        if href and '/qa/' in href:
            qa_items.append({
                'url': urljoin(BASE_URL, href),
                'title': title,
                'condition': condition_name,
                'specialty': specialty
            })
    
    # Remove duplicates
    seen = set()
    unique_items = []
    for item in qa_items:
        if item['url'] not in seen:
            seen.add(item['url'])
            unique_items.append(item)
    
    return unique_items


def extract_qa_content(session, qa_item):
    """
    Extract the full Q&A content from a single question page.
    Returns dict with: context_question, patient_question, answer, speciality, category
    """
    url = qa_item['url']
    html = fetch_page(session, url)
    
    if not html:
        return None
    
    soup = BeautifulSoup(html, 'html.parser')
    
    try:
        # Extract the question content
        question_text = ""
        answer_text = ""
        doctor_name = ""
        
        # Try different selectors for question
        # The question is usually in a main content area
        question_elem = soup.find('div', class_=re.compile(r'question|patient-query', re.I))
        if not question_elem:
            question_elem = soup.find('article')
        if not question_elem:
            # Try to find the main text content
            main_content = soup.find('main') or soup.find('div', class_='container')
            if main_content:
                paragraphs = main_content.find_all('p')
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    if text.startswith('Hello doctor') or 'I am' in text[:50]:
                        question_text = text
                        break
        else:
            question_text = question_elem.get_text(strip=True)
        
        # If still no question, try the page body text
        if not question_text:
            body_text = soup.get_text()
            # Look for patterns like "Hello doctor" which typically start patient questions
            hello_match = re.search(r'(Hello doctor[\s\S]*?)(?=Answer:|Doctor\'s Response|$)', body_text, re.I)
            if hello_match:
                question_text = hello_match.group(1).strip()
        
        # Extract answer
        answer_elem = soup.find('div', class_=re.compile(r'answer|doctor-response|reply', re.I))
        if not answer_elem:
            # Try to find answer after specific markers
            body_text = soup.get_text()
            answer_match = re.search(r'(?:Answer:|Doctor\'s Response:|Hi,)([\s\S]*?)(?:Related Questions|Similar Questions|$)', body_text, re.I)
            if answer_match:
                answer_text = answer_match.group(1).strip()
        else:
            answer_text = answer_elem.get_text(strip=True)
        
        # Extract doctor name
        doctor_elem = soup.find('a', href=re.compile(r'/doctor/'))
        if doctor_elem:
            doctor_name = doctor_elem.get_text(strip=True)
        
        # Clean up texts
        question_text = clean_text(question_text)
        answer_text = clean_text(answer_text)
        
        if not question_text or len(question_text) < 50:
            return None
        
        # Create context from first part of question
        context = extract_context(question_text)
        
        return {
            'context_question': context,
            'patient_question': question_text,
            'answer': answer_text,
            'doctor_name': doctor_name,
            'speciality': qa_item['specialty'],
            'category': qa_item['condition'],
            'source_url': url
        }
        
    except Exception as e:
        print(f"⚠️ Error extracting content from {url}: {e}")
        return None


def clean_text(text):
    """Clean and normalize text."""
    if not text:
        return ""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep punctuation
    text = re.sub(r'[^\w\s.,!?;:\'\"-]', '', text)
    return text.strip()


def extract_context(question):
    """Extract a short context from the question."""
    if not question:
        return ""
    # Take first 1-2 sentences as context
    sentences = re.split(r'[.!?]', question)
    if len(sentences) >= 2:
        return '. '.join(sentences[:2]).strip() + '.'
    return question[:200] if len(question) > 200 else question


def scrape_specialty(specialty_name, conditions, session):
    """Scrape all Q&A for a given specialty."""
    print(f"\n{'='*60}")
    print(f"📂 Scraping specialty: {specialty_name}")
    print(f"   Conditions: {len(conditions)}")
    print(f"{'='*60}")
    
    all_qa = []
    
    for i, condition in enumerate(conditions, 1):
        print(f"\n  [{i}/{len(conditions)}] {condition['name']}...")
        
        # Get Q&A list for this condition
        qa_list = extract_qa_list_from_condition(
            session, 
            condition['url'], 
            condition['name'], 
            specialty_name
        )
        
        print(f"      Found {len(qa_list)} Q&A items")
        
        # Extract content from each Q&A
        for j, qa_item in enumerate(qa_list[:MAX_QA_PER_CATEGORY], 1):
            qa_content = extract_qa_content(session, qa_item)
            if qa_content:
                all_qa.append(qa_content)
                if j % 10 == 0:
                    print(f"      Extracted {j}/{len(qa_list[:MAX_QA_PER_CATEGORY])} Q&As")
    
    return all_qa


def save_results(specialty_name, data):
    """Save scraped data to JSON file."""
    safe_name = re.sub(r'[^\w\s-]', '', specialty_name).strip().replace(' ', '_')
    output_file = os.path.join(OUTPUT_DIR, f"{safe_name}.json")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Saved {len(data)} Q&As to {output_file}")
    return output_file


def create_summary(all_results):
    """Create a summary of all scraped data."""
    summary = {
        'scraped_at': datetime.now().isoformat(),
        'total_qa': sum(len(v) for v in all_results.values()),
        'specialties': {},
        'source': 'icliniq.com'
    }
    
    for specialty, data in all_results.items():
        categories = {}
        for item in data:
            cat = item.get('category', 'Unknown')
            categories[cat] = categories.get(cat, 0) + 1
        
        summary['specialties'][specialty] = {
            'total_qa': len(data),
            'categories': categories
        }
    
    summary_file = os.path.join(OUTPUT_DIR, '_summary.json')
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    print(f"\n📊 Summary saved to {summary_file}")
    return summary


def main():
    """Main scraping pipeline."""
    print("="*60)
    print("🏥 iCliniq Medical Q&A Scraper")
    print("="*60)
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Max Q&A per category: {MAX_QA_PER_CATEGORY}")
    print()
    
    # Step 1: Get all specialties and conditions
    specialties = extract_specialties_and_conditions()
    
    if not specialties:
        print("❌ No specialties found. Exiting.")
        return
    
    # Step 2: Scrape each specialty
    session = get_session()
    all_results = {}
    
    for specialty_name, conditions in specialties.items():
        if not conditions:
            continue
            
        try:
            qa_data = scrape_specialty(specialty_name, conditions, session)
            if qa_data:
                all_results[specialty_name] = qa_data
                save_results(specialty_name, qa_data)
        except Exception as e:
            print(f"❌ Error scraping {specialty_name}: {e}")
            continue
    
    # Step 3: Create summary
    summary = create_summary(all_results)
    
    print("\n" + "="*60)
    print("🎉 SCRAPING COMPLETE!")
    print("="*60)
    print(f"Total Q&As scraped: {summary['total_qa']}")
    print(f"Specialties processed: {len(summary['specialties'])}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
