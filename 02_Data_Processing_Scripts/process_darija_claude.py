"""
process_darija_claude.py
========================
Processes Raw Darija QA items using Anthropic (Claude) into standard structure.
"""

import os
import json
import time
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from anthropic import Anthropic, RateLimitError, APIError
from pydantic import BaseModel, ValidationError
from typing import List, Literal

sys.stdout.reconfigure(encoding='utf-8')

# API Key given by the user
os.environ['ANTHROPIC_API_KEY'] = 'sk-ant-YOUR_CLAUDE_KEY_HERE'
client = Anthropic()

# Directories
SOURCE_DIR = "processed_json"
OUTPUT_DIR = "scraped_processed_darija"
os.makedirs(OUTPUT_DIR, exist_ok=True)

class Entities(BaseModel):
    age: List[str] = []
    medicament: List[str] = []
    sympt: List[str] = []
    medical_field: List[str] = []
    disease: List[str] = []
    Test: List[str] = []
    Result: List[str] = []

class MedicalSample(BaseModel):
    question: str
    context_question: str
    answer: str
    language: str
    urgency: Literal["High", "Moyen", "Faible"]
    speciality: str
    article_title: str
    entities: Entities

SYSTEM_PROMPT = """You are a medical data preprocessing assistant.
Your task is to transform a raw Moroccan Darija QA JSON into a clean, structured, and enriched training sample matching a STRICT JSON schema.

STRICT RULES:
- Preserve the ORIGINAL meaning (no hallucination).
- Keep all questions and answers in Moroccan Darija exactly as they are (or corrected for spelling gently).
- Remove basic greetings ("Hello", "Hi doctor", "Salam") from the questions.
- Extract medical entities properly in English or French or Darija if appropriate.

----------------------------------
FIELDS TRANSFORMATION:

1. question: Use the full patient question in Darija (removing "Salam", "Hi doctor", etc.).
2. context_question: Summarize the essential symptoms/context of the Darija question (< 40 words, in Darija).
3. answer: Use the doctor's answer in Darija, removing generic greetings/closings (< 80 words).
4. language: "Moroccan Darija"
5. urgency: Analyze urgency: "High", "Moyen", or "Faible".
6. speciality: Map the medical field properly (use the category name provided).
7. article_title: Empty string "" if no title.
8. entities: Extract ONLY these lists: ["age", "medicament", "sympt", "medical_field", "disease", "Test", "Result"]. If none, use empty list [].

OUTPUT FORMAT (STRICT valid JSON, DO NOT wrap in Markdown code blocks):
{
  "question": "<cleaned question>",
  "context_question": "<context_question>",
  "answer": "<cleaned answer>",
  "language": "Moroccan Darija",
  "urgency": "Moyen",
  "speciality": "<speciality>",
  "article_title": "",
  "entities": {
    "age": [],
    "medicament": [],
    "sympt": [],
    "medical_field": [],
    "disease": [],
    "Test": [],
    "Result": []
  }
}
"""

def process_batch(items, max_retries=3):
    user_content = json.dumps(items, ensure_ascii=False)
    
    # Send a prompt to process a batch of items and return a JSON list of objects
    batch_prompt = f"Please process this list of raw JSON objects and output a strict JSON list `[...]` containing the formatted objects matching the required schema. Ensure the output is JUST the JSON array and parseable.\nINPUT:\n{user_content}"
    
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=2500,
                temperature=0.1,
                system=SYSTEM_PROMPT,
                messages=[
                    {"role": "user", "content": batch_prompt},
                    {"role": "assistant", "content": "["}
                ]
            )
            raw_text = "[" + response.content[0].text
            
            # Simple cleanup for json load
            raw_text = raw_text.strip()
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3].strip()
            
            parsed = json.loads(raw_text)
            if not isinstance(parsed, list):
                if isinstance(parsed, dict) and "data" in parsed:
                    parsed = parsed["data"]
            
            # Pydantic validation
            valid_items = []
            for item in parsed:
                validated = MedicalSample(**item)
                valid_items.append(validated.model_dump())
            
            # If counts don't exactly match but we got at least some data
            if len(valid_items) > 0:
                if len(valid_items) != len(items):
                    print(f"  Warning: Only got {len(valid_items)}/{len(items)} processed outputs.")
                time.sleep(5)  # Pace requests to respect rate limits
                return valid_items
                
        except (RateLimitError, APIError) as e:
            print(f"API Error (Attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep((attempt + 2) * 5)
        except Exception as e:
            print(f"Processing Error (Attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep((attempt + 2) * 2)

    return []

def process_file(filename):
    file_path = os.path.join(SOURCE_DIR, filename)
    out_path = os.path.join(OUTPUT_DIR, filename)
    
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    raw_count = len(data)
    
    # Resume Logic
    if os.path.exists(out_path):
        with open(out_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
        ratio = len(existing) / raw_count * 100 if raw_count else 0
        if ratio >= 80:
            print(f"[{filename}] Done ({len(existing)}/{raw_count}, {ratio:.0f}%). Skipping.")
            return len(existing)
        else:
            print(f"[{filename}] INCOMPLETE ({len(existing)}/{raw_count}, {ratio:.0f}%). Re-processing...")
            os.remove(out_path)
            
    print(f"Processing: {filename} ({raw_count} items)")
    
    # Dynamic batching: Claude can handle more context but output token limit is max 4096.
    # An item is ~250 tokens in output. Batch size = 10 items per API call.
    BATCH_SIZE = 10
    batches = [data[i:i+BATCH_SIZE] for i in range(0, len(data), BATCH_SIZE)]
    
    # Load previously processed if resuming incrementally
    processed_results = []
    if os.path.exists(out_path):
        with open(out_path, "r", encoding="utf-8") as f:
            try:
                processed_results = json.load(f)
            except json.JSONDecodeError:
                processed_results = []
        
        if len(processed_results) > 0:
            print(f"  [{filename}] Resuming from {len(processed_results)} items...", flush=True)
            # Skip batches that are completely covered by existing results
            start_batch = len(processed_results) // BATCH_SIZE
            batches = batches[start_batch:]
            
    with ThreadPoolExecutor(max_workers=3) as executor:
        future_to_batch = {executor.submit(process_batch, batch): batch for batch in batches}
        for future in as_completed(future_to_batch):
            res = future.result()
            if res:
                processed_results.extend(res)
            
            print(f"  [{filename}] Progress: {len(processed_results)}/{raw_count} items...", flush=True)
            # Incremental save
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(processed_results, f, ensure_ascii=False, indent=2)
                
    return len(processed_results)

def main():
    files = [f for f in os.listdir(SOURCE_DIR) if f.endswith(".json")]
    print(f"Found {len(files)} files in {SOURCE_DIR}.")
    
    total = 0
    for file in files:
        count = process_file(file)
        total += count
        
    print("=" * 60)
    print(f"DONE! Total structured items saved to {OUTPUT_DIR}: {total}")
    print("=" * 60)

if __name__ == "__main__":
    main()
