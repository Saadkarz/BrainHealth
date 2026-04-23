"""
iCliniq Obstetrics and Gynecology Scraper with SELENIUM (Infinite Scroll)
==========================================================================
Uses Selenium to scroll down and load ALL Q&A from each category.

Output format:
{
    "id": 1,
    "url": "https://...",
    "context_question": "...",
    "question_patient": "...",
    "answer_doctor": "...",
    "specialty": "Obstetrics and Gynecology",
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
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "OBGYN_FULL.json")

CONFIG = {
    'scroll_pause': 2.5,
    'max_scrolls': 500,
    'request_delay': 0.3,
    'no_change_limit': 8,
}

os.makedirs(OUTPUT_DIR, exist_ok=True)

# All OBGYN categories from the website
OBGYN_CATEGORIES = [
    "pregnancy", "delayed-period", "stress", "contraceptive-pill", "abdominal-pain",
    "menstrual-irregularity", "polycystic-ovarian-disease-pcod", "missed-period",
    "polycystic-ovary-syndrome-pcos", "vaginal-discharge", "vaginal-disorders",
    "beta-hcg-human-chorionic-gonadotropin", "hormonal-imbalance", "paracetamol",
    "frequent-urination", "clotrimazole", "birth-control-pill", "spotting",
    "withdrawal-bleeding", "ovulation", "vitamin-b12-deficiency", "folic-acid",
    "genital-warts", "unwanted-72", "breast-cancer", "cigarette-smoking",
    "ovarian-cysts", "gain-weight", "piles", "antifungal", "colonoscopy",
    "pregnancy-scare", "diet-plan", "emergency-contraception", "hpv",
    "ectopic-pregnancy", "i-pill", "delayed-conception", "brown-discharge",
    "protected-sex", "white-discharge", "pregnancy-complications", "infertility",
    "short-penis", "clindamycin", "yeast-infection", "endometriosis",
    "norethisterone", "irregular-bleeding", "abortion-pills", "hot-fomentation",
    "implantation-bleeding", "anal-itching", "polycystic-ovarian-disease",
    "lighter-periods", "menstrual-bleeding", "polycystic-ovary-syndrome",
    "breakage-of-condom", "fasting-blood-sugar-fbs", "progesterone", "precum",
    "bacterial-vaginosis", "contraception-methods", "combined-oral-contraceptive-pill-cocp",
    "c-section", "contact-dermatitis", "intrauterine-device-iud", "estradiol",
    "osteoporosis", "candida-infection", "breast-pain", "pelvic-pain",
    "follicle-stimulating-hormone", "tranexamic-acid", "health-anxiety",
    "hysterectomy", "transvaginal-scan", "high-risk-pregnancy", "amniocentesis",
    "laparoscopy", "levonorgestrel", "drug-side-effects", "nutrition-deficiency",
    "bartholins-cyst", "medroxyprogesterone", "abnormal-uterine-bleeding",
    "antenatal-ultrasonography", "mefenamic-acid", "premenstrual-syndrome",
    "meditational-yoga", "post-prandial-blood-sugar-level", "prolonged-period",
    "cystitis", "brown-spots", "barrier-contraception", "progesterone-tablet",
    "iui", "appendicitis", "hbsag", "mid-cycle-spotting", "birth-control-methods",
    "vaginal-swab", "medical-termination-of-pregnancy-mtp", "kalarchi-choornam",
    "luteinizing-hormone-lh", "intermenstrual-bleeding", "menorrhagia",
    "dilation-and-curettage-dc", "performance-anxiety",
    "venereal-disease-research-laboratory-vdrl-test", "perimenopause",
    "ingrown-hair", "mifepristone", "hymen-rupture", "delayed-pregnancy",
    "cysts", "premature-baby", "high-colored-urine", "pms", "beclomethasone",
    "breast-examination", "pap-test", "clomiphene", "cervical-polyp",
    "betamethasone-dipropionate", "amenorrhea", "trimethoprim", "frenulum-tear",
    "hyperprolactinemia", "copper-t", "menstrual-cramp", "cloudy-urine",
    "depot-injection-for-contraception", "methylprednisolone", "hcg-injections",
    "yasmin-pill", "sex-abstinence", "vaginal-wash", "pubic-itching",
    "hysterosalpingography", "staphylococcal-infection", "hydroxyzine", "hymen",
    "threatened-a-miscarriage", "ethinylestradiol-ee", "anomaly-scan",
    "desogestrel", "drug-addiction", "lichen-sclerosus", "pustules",
    "karyotyping", "medroxyprogesterone-acetate", "igg-positive",
    "sex-during-pregnancy", "placenta-previa", "meprate", "myomectomy",
    "giddiness", "bulky-uterus", "ovulation-study", "blood-disorder",
    "bed-rest", "blood-donation", "citalopram", "torch-test", "withdrawal-method",
    "caffeine", "morning-sickness", "pelvic-inflammatory-disease-pid",
    "genetic-testing", "tinidazole", "suture-site-infection",
    "astheno-teratozoospermia", "hsv-igg-test", "hydrosalpinx", "small-breast",
    "irregular-menstrual-cycle", "transvaginal-sonography", "missed-abortion",
    "watery-eyes", "nipple-discharge", "vaginal-tightening", "pus-filled-bumps",
    "progesterone-deficiency", "terminate-pregnancy", "sugar-free-diet",
    "passive-smoking", "anticoagulant-therapy", "drospirenone", "fetal-anomalies",
    "cesarean-section-c-sec", "cytomegalovirus", "vulval-pain", "ketone",
    "gestational-age", "urinary-problems", "lactation", "recurrent-herpes",
    "flavoxate-hydrochloride", "preterm-labor", "trisomy", "fetal-pole",
    "precancerous-lesion", "late-conception", "speculum-examination",
    "methamphetamine", "cyproterone-acetate", "normal-anatomy-variant",
    "ovulation-kit", "gestational-sac", "oligospermia", "ovulation-pain",
    "pruritus", "occlusive-dressing", "tumor-marker", "laparoscopic-removal-of-cyst",
    "endometrial-biopsy", "spinal-anesthesia", "mthfr-mutation", "fetal-movements",
    "healthy-weight", "progesterone-withdrawal", "stress-busting-techniques",
    "shaving", "dydrogesterone", "implantation", "secretion-of-seminal-fluid",
    "blighted-ovum", "labour-contractions", "uterine-disorders",
    "premature-ovarian-failure", "defecation", "tablet-orlistat", "tampons",
    "prepone-periods", "eltroxin", "ovarian-tumor", "vaginal-fluid",
    "foley-catheter", "anti-delta-anti-d-injections", "premarital-counseling",
    "dream-analysis", "obstetric-cholestasis", "chemicals", "cervical-cerclage",
    "brain-development-inhibition", "blocked-sebaceous-gland",
    "postmenopausal-period", "pull-out-method", "estrogen-deficiency",
    "inguinal-lymphadenopathy", "etonogestrel-implant", "myo-inositol",
    "virginity", "down-syndrome", "endometrial-cancer", "progestin",
    "pre-pregnancy-planning", "condom-allergy", "break-through-bleeding",
    "lh-surge", "antibacterial-creams", "betamethasone-valerate", "igm-positive",
    "hygienic-precautions", "doxylamine-succinate", "secondary-amenorrhea",
    "breast-disorders", "pouch-of-douglas", "listeriosis", "cabergoline",
    "vaginal-pessary", "rh-negative", "breast-infection", "drug-dependence",
    "postcoital-spotting", "pyridoxine-hydrochloride", "vaginal-secretion",
    "post-surgical-bleeding", "hrt", "cervical-mucus", "hormones",
    "amniotic-fluid", "patent-ductus-arteriosus-pda", "hemorrhagic-cyst",
    "preeclampsia", "drotaverine", "benzathine-penicillin", "harmoni-f",
    "estrogen", "subchorionic-hemorrhage", "vaginal-birth",
    "hyoscine-butylbromide", "concentrated-urine", "anembryonic-gestation",
    "baby-position", "cervical-intraepithelial-neoplasm", "topical-estrogen",
    "atrophic-vaginitis", "sperm-formation", "hard-stool-impaction",
    "subserosal-fibroid", "punch-biopsy", "mittelschmerz", "timed-intercourse",
    "meftal-spas"
]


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


class OBGYNSeleniumScraper:
    """Scraper for Obstetrics and Gynecology using Selenium."""
    
    def __init__(self):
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
        print("🌐 Setting up Chrome WebDriver...")
        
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
        print("✅ WebDriver ready")
    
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
            print(f" ❌ Failed to load page: {e}")
            return []
        
        collected_urls = set()
        last_count = 0
        no_change_count = 0
        scroll_count = 0
        
        print(f"        🔄 Scrolling...", end="", flush=True)
        
        while scroll_count < CONFIG['max_scrolls']:
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            # Scroll in steps
            current_position = self.driver.execute_script("return window.pageYOffset")
            target_position = last_height
            step = 500
            
            while current_position < target_position:
                current_position += step
                self.driver.execute_script(f"window.scrollTo(0, {current_position});")
                time.sleep(0.2)
            
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(CONFIG['scroll_pause'])
            
            # Try clicking load more buttons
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
            
            # Collect Q&A links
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
                                'specialty': 'Obstetrics and Gynecology',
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
        
        print(f"\n  📋 {category_name}...")
        
        # Scroll and collect URLs
        print(f"      🔄 Scrolling to load all Q&A...")
        qa_urls = self.scroll_and_collect_urls(category_url)
        print(f"      📄 Found {len(qa_urls)} Q&A URLs")
        
        if not qa_urls:
            print(f"      ⚠️ No Q&A found (skipping)")
            self.stats['skipped'] += 1
            return []
        
        # Extract data
        category_data = []
        print(f"      📥 Extracting Q&A data...")
        
        for i, url in enumerate(qa_urls, 1):
            data = self.extract_qa_from_page(url, category_name)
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
        print("\n" + "="*70)
        print("🩺 iCliniq OBSTETRICS & GYNECOLOGY Scraper (SELENIUM)")
        print("="*70)
        print(f"Output: {OUTPUT_FILE}")
        print(f"Categories to scrape: {len(OBGYN_CATEGORIES)}")
        print()
        
        try:
            self.setup_driver()
            
            print(f"\n📂 Scraping {len(OBGYN_CATEGORIES)} categories...")
            print("-"*70)
            
            # Scrape each category
            for i, cat_slug in enumerate(OBGYN_CATEGORIES, 1):
                print(f"\n[{i}/{len(OBGYN_CATEGORIES)}]", end="")
                self.scrape_category(cat_slug)
                
                # Save after each category
                self.save_progress()
                print(f"      💾 Saved ({len(self.all_data)} total Q&A)")
            
            # Final save
            self.save_progress()
            
            # Summary
            print("\n" + "="*70)
            print("✅ SCRAPING COMPLETE!")
            print("="*70)
            print(f"   Total Q&A extracted: {self.stats['qa']}")
            print(f"   Categories scraped: {self.stats['categories']}")
            print(f"   Categories skipped: {self.stats['skipped']}")
            print(f"   Errors: {self.stats['errors']}")
            print(f"   Output file: {OUTPUT_FILE}")
            
            # Summary file
            summary = {
                'scraped_at': datetime.now().isoformat(),
                'specialty': 'Obstetrics and Gynecology',
                'total_qa': len(self.all_data),
                'categories_scraped': self.stats['categories'],
                'categories_skipped': self.stats['skipped'],
                'errors': self.stats['errors']
            }
            
            summary_file = os.path.join(OUTPUT_DIR, "OBGYN_summary.json")
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            
            print(f"\n📊 Summary: {summary_file}")
        
        finally:
            self.close_driver()


def main():
    scraper = OBGYNSeleniumScraper()
    scraper.run()


if __name__ == "__main__":
    main()
