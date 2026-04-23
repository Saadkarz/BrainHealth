# Brain Medical Dataset Pipeline

This repository contains the end-to-end pipeline used for building a high-quality, structured medical Q&A dataset from [iCliniq](https://www.icliniq.com/). The final dataset is designed for fine-tuning a medical Large Language Model (LLM) for the HELIX-FT / BRAIN HEALTH project.

---

## 📊 Dataset Statistics

**Raw Data Collected:** \~19,007 items  
**Processed & Cleaned Data:** 18,876 items across 14 specialties  

| Specialty | Processed Items |
| :--- | :--- |
| Internal Medicine | 7,065 |
| OBGYN | 3,725 |
| Dentistry | 1,766 |
| Pediatrics | 1,732 |
| Hematology | 1,115 |
| Endocrinology | 961 |
| Cardiology | 797 |
| Family Physician | 712 |
| Infertility | 376 |
| Pulmonology | 160 |
| Spine Health | 134 |
| HIV AIDS specialist | 129 |
| Surgical Gastroenterology | 102 |
| Radiodiagnosis *(merged with Sonologist & Radiotherapy)* | 41 |
| Spine Surgery | 61 |
| **TOTAL** | **18,876** |

---

## ⚙️ Architecture & Scripts

The pipeline consists of four main phases: **Scraping**, **Title Fixing**, **Processing/NER**, and **Auditing/Cleaning**.

### Phase 1: Scraping Raw Data
Scripts used to extract the raw Q&A data from iCliniq using nested infinite scrolling and JSON-LD extraction.

1. `scrape_specialties.py`
   - **Method:** Uses Selenium `webdriver`.
   - **Target:** General specialties that have sub-conditions (e.g., Cardiology has "Arrhythmia", "Heart Attack", etc.).
   - **Output:** Saves to `scraped_data/<specialty>_FULL.json`.
2. `scrape_by_specialty.py`
   - **Method:** Uses Playwright `sync_playwright` (to trigger specific lazy-loading JS events).
   - **Target:** Direct specialty pages (e.g., Pulmonology, Spine Health) that don't have defined sub-condition pages but rely on an infinite scroll of Q&As.

### Phase 2: Title Correction
The raw data initially had missing or inaccurate H1 titles (using the `<title>` tag instead of the actual `<h1>` article title).

1. `fix_article_titles.py`
   - Fetches the true `<h1>` heading for each linked medical article and updates the corresponding entries. Features a caching system (`_title_cache.json`) to minimize HTTP requests.
2. `fix_question_titles.py`
   - Extracts the missing H1 question titles from the actual Q&A URLs asynchronously, ensuring accurate representation of the patient's core question.

### Phase 3: Processing & NER Extraction
The core cleaning logic utilizing OpenAI's `gpt-4o-mini`.

1. `process_scraped_data.py`
   - **Input:** `scraped_data/*_FULL.json`
   - **Output:** structured output in `scraped_processed/*.json`
   - **Key Features:**
     - Dynamic batching to optimize API calls.
     - Exponential backoff for API rate limits and quota handling.
     - Resumable architecture (skips already processed specialties).
   - **Action:** Cleans the text, shortens context (≤ 40 words), shortens doctor answers (≤ 80 words), scores urgency, and extracts Medical Named Entity Recognition (NER) items:
     - `age`, `medicament`, `sympt`, `medical_field`, `disease`, `Test`, `Result`.

### Phase 4: Final Auditing & Optimization
Validating the final data specifically for LLM fine-tuning readiness.

1. `audit_finetune_readiness.py`
   - Generates a detailed audit of the dataset including class balance, empty field ratios, NER coverage, length outliers, and exact/partial duplicates.
2. `fix_finetune_issues.py`
   - Addressed audit findings by:
     1. Normalizing languages (e.g., changing `"en"` to `"English"`).
     2. Stripping unnecessary greetings (e.g., "Hello doctor") and capitalizing.
     3. Deduplicating cross-pollinated identical questions.
   - Merged extremely small related datasets (Sonologist and Radiotherapy were merged into Radiodiagnosis).

---

## 🛠 Prerequisites & Usage

1. **Install Requirements:**
   ```bash
   pip install selenium webdriver-manager beautifulsoup4 requests playwright openai tenacity tqdm pydantic
   playwright install chromium
   ```

2. **Environment Variable:**
   Provide your OpenAI API key to run processing steps.
   ```powershell
   $env:OPENAI_API_KEY="sk-proj-..."
   ```

3. **Running the Full Pipeline (from scratch):**
   ```bash
   # 1. Scrape data
   python scrape_specialties.py
   python scrape_by_specialty.py

   # 2. Fix Titles
   python fix_article_titles.py
   python fix_question_titles.py

   # 3. Process & Extract NER
   python process_scraped_data.py

   # 4. Audit & Fix Final Output
   python audit_finetune_readiness.py
   python fix_finetune_issues.py
   ```

## 📝 Schema Example
The processed dataset strictly adheres to the following Pydantic schema structure:
```json
{
  "question": "Can high BP cause chest pain?",
  "context_question": "Patient experiencing sharp chest pain and has a history of high blood pressure.",
  "answer": "Yes, high blood pressure can lead to chest pain (angina). Please consult a cardiologist.",
  "language": "English",
  "urgency": "High",
  "speciality": "Cardiology",
  "article_title": "Hypertension and Angina",
  "entities": {
    "age": [],
    "medicament": [],
    "sympt": ["chest pain"],
    "medical_field": ["Cardiology"],
    "disease": ["high blood pressure", "angina"],
    "Test": [],
    "Result": []
  }
}
```
