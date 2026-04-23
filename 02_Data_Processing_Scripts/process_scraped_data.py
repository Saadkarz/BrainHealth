"""
process_scraped_data.py
=======================
Cleans scraped iCliniq Q&A data and produces structured, enriched
training samples with NER entities, using OpenAI gpt-4o-mini.

Optimizations:
  - Dynamic batching (~5000 input tokens per API call)
  - Truncation of verbose Q/A to save tokens
  - Resume support + incremental saves
  - Immediate abort on quota exhaustion
"""

import os
import sys
import json
import time
import re
from openai import OpenAI

# ==========================================
# CONFIGURATION
# ==========================================
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    print("ERROR: OPENAI_API_KEY environment variable not set.")
    print("Set it with: $env:OPENAI_API_KEY = 'sk-...'")
    sys.exit(1)

client = OpenAI(api_key=OPENAI_API_KEY)
MODEL_NAME = "gpt-4o-mini"

SCRAPED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraped_data")
OUTPUT_DIR  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraped_processed")
os.makedirs(OUTPUT_DIR, exist_ok=True)

QUOTA_EXHAUSTED = False

# Context window optimization
MAX_INPUT_CHARS    = 20000
MAX_Q_CHARS        = 400
MAX_A_CHARS        = 800
MIN_Q_CHARS        = 30
MIN_A_CHARS        = 30
SAVE_EVERY_BATCHES = 10
MAX_RETRIES        = 3

# ==========================================
# SYSTEM PROMPT
# ==========================================
SYSTEM_PROMPT = """You are a medical data preprocessing assistant.

Your task is to transform a raw medical QA JSON into a clean, structured, and enriched training sample.

STRICT RULES:
- Preserve the ORIGINAL meaning (no hallucination, no added information)
- Keep important medical keywords
- Do NOT modify the title
- Keep medications and dosages exactly
- Only extract relevant medical entities

----------------------------------

FIELDS TRANSFORMATION:

1. QUESTION:
- Use the title EXACTLY as provided

2. CONTEXT_QUESTION:
- Clean and summarize the patient question
- Remove greetings and unnecessary text
- Keep symptoms, duration, medications, and key actions
- Max length: <= 40 words

3. ANSWER:
- Clean and summarize the doctor's answer
- Remove non-medical text
- Keep diagnosis, treatment, and recommendations
- Preserve medications and dosages
- Max length: <= 80 words

4. LANGUAGE:
- Detect language of the original question

5. URGENCY:
- High / Moyen / Faible

6. SPECIALITY:
- Keep as provided

7. ARTICLE_TITLE:
- Extract from article_title field
- Keep EXACT title (do not modify)

8. ENTITIES (VERY IMPORTANT):
Extract ONLY these categories:

- age
- medicament
- sympt
- medical_field
- disease
- Test
- Result

Rules:
- Return only entities present in text
- Do NOT invent entities
- Keep original wording

----------------------------------

OUTPUT FORMAT (STRICT JSON):

{
  "question": "<title unchanged>",
  "context_question": "<cleaned question>",
  "answer": "<cleaned answer>",
  "language": "<language>",
  "urgency": "<High | Moyen | Faible>",
  "speciality": "<speciality>",
  "article_title": "<article title>",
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

----------------------------------

IMPORTANT:
- No extra text
- No explanations
- JSON only
- Keep structure consistent
"""

# ==========================================
# TEXT UTILITIES
# ==========================================
def sanitize_text(text):
    if not isinstance(text, str):
        return ""
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    text = text.replace('"', "'")
    text = text.replace('\\', '')
    return text.strip()


def truncate(text, max_len):
    if len(text) <= max_len:
        return text
    t = text[:max_len]
    last = max(t.rfind('. '), t.rfind('? '), t.rfind('! '))
    if last > max_len * 0.5:
        return t[:last + 1]
    return t.rstrip() + "..."


def is_valid_qa(item):
    q = item.get("question_patient", "")
    a = item.get("answer_doctor", "")
    return bool(q and a and len(q) >= MIN_Q_CHARS and len(a) >= MIN_A_CHARS)


# ==========================================
# DYNAMIC BATCHING
# ==========================================
def build_batches(items, max_chars=MAX_INPUT_CHARS):
    batches = []
    current_batch = []
    current_chars = 0

    for item in items:
        q = truncate(sanitize_text(item["question_patient"]), MAX_Q_CHARS)
        a = truncate(sanitize_text(item["answer_doctor"]), MAX_A_CHARS)
        title = sanitize_text(item.get("context_question", ""))[:200]
        specialty = item.get("specialty", "Unknown")

        # Extract article title
        art_titles = item.get("article_title", [])
        art_title = ""
        if isinstance(art_titles, list) and art_titles:
            if isinstance(art_titles[0], dict):
                art_title = art_titles[0].get("title", "")
            elif isinstance(art_titles[0], str):
                art_title = art_titles[0]

        item_chars = len(q) + len(a) + len(title) + 80
        if current_chars + item_chars > max_chars and current_batch:
            batches.append(current_batch)
            current_batch = []
            current_chars = 0

        current_batch.append({
            "title": title,
            "question": q,
            "answer": a,
            "specialty": specialty,
            "article_title": art_title
        })
        current_chars += item_chars

    if current_batch:
        batches.append(current_batch)

    return batches


# ==========================================
# API CALL
# ==========================================
def make_user_prompt(batch):
    items_text = ""
    for i, item in enumerate(batch, 1):
        items_text += f"\n--- Item {i} ---\n"
        items_text += f"Title: {item['title']}\n"
        items_text += f"Question: {item['question']}\n"
        items_text += f"Answer: {item['answer']}\n"
        items_text += f"Speciality: {item['specialty']}\n"
        items_text += f"Article_title: {item['article_title']}\n"

    return f"""Process EACH item below according to the rules.
Return a JSON object: {{"results": [...]}}

Items to process:
{items_text}"""


def annotate_batch(batch):
    global QUOTA_EXHAUSTED
    prompt = make_user_prompt(batch)

    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.3
            )
            content = response.choices[0].message.content
            parsed = json.loads(content)

            if isinstance(parsed, dict):
                for val in parsed.values():
                    if isinstance(val, list):
                        return val
            return parsed if isinstance(parsed, list) else []

        except Exception as e:
            error_str = str(e)
            print(f"  API error (attempt {attempt+1}/{MAX_RETRIES}): {e}")
            if 'insufficient_quota' in error_str or 'billing' in error_str:
                print("  FATAL: API quota exhausted. Stopping.")
                QUOTA_EXHAUSTED = True
                return []
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** (attempt + 1))
            else:
                print(f"  Batch abandoned after {MAX_RETRIES} attempts.")
                return []


# ==========================================
# POST-VALIDATION
# ==========================================
def post_validate(results):
    clean = []
    for item in results:
        if not isinstance(item, dict):
            continue
        q = item.get("question", "")
        a = item.get("answer", "")
        if not q or not a:
            continue

        entities = item.get("entities", {})
        if not isinstance(entities, dict):
            entities = {}

        clean.append({
            "question": q,
            "context_question": item.get("context_question", ""),
            "answer": a,
            "language": item.get("language", ""),
            "urgency": item.get("urgency", ""),
            "speciality": item.get("speciality", ""),
            "article_title": item.get("article_title", ""),
            "entities": {
                "age": entities.get("age", []),
                "medicament": entities.get("medicament", []),
                "sympt": entities.get("sympt", []),
                "medical_field": entities.get("medical_field", []),
                "disease": entities.get("disease", []),
                "Test": entities.get("Test", []),
                "Result": entities.get("Result", [])
            }
        })
    return clean


# ==========================================
# PIPELINE
# ==========================================
def process_specialty(file_path):
    global QUOTA_EXHAUSTED
    filename = os.path.basename(file_path)
    specialty_key = filename.replace("_FULL.json", "")
    specialty_name = specialty_key.replace("_", " ")

    output_file = os.path.join(OUTPUT_DIR, f"{specialty_name}.json")

    with open(file_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    raw_count = len(raw_data)

    # Resume support: only skip if >= 50% of raw items were processed
    if os.path.exists(output_file):
        with open(output_file, "r", encoding="utf-8") as f:
            existing = json.load(f)
        ratio = len(existing) / raw_count * 100 if raw_count else 0
        if ratio >= 50:
            print(f"\n  [{specialty_name}] Done ({len(existing)}/{raw_count}, {ratio:.0f}%). Skipping.")
            return len(existing)
        else:
            print(f"\n  [{specialty_name}] INCOMPLETE ({len(existing)}/{raw_count}, {ratio:.0f}%). Re-processing...")
            os.remove(output_file)

    print(f"\n{'='*60}")
    print(f"  Processing: {specialty_name}")
    print(f"{'='*60}")
    print(f"  Raw items: {raw_count}")

    valid_items = [item for item in raw_data if is_valid_qa(item)]
    print(f"  Valid items: {len(valid_items)}")

    if not valid_items:
        print(f"  No valid items. Skipping.")
        return 0

    batches = build_batches(valid_items)
    avg = len(valid_items) / len(batches) if batches else 0
    print(f"  Batches: {len(batches)} (avg {avg:.1f} items/batch)")

    all_results = []
    start_time = time.time()

    for batch_idx, batch in enumerate(batches):
        batch_num = batch_idx + 1
        elapsed = time.time() - start_time
        if batch_idx > 0:
            eta = (elapsed / batch_idx) * (len(batches) - batch_idx) / 60
            eta_str = f"ETA: {eta:.1f}min"
        else:
            eta_str = "ETA: ..."

        print(f"  Batch {batch_num}/{len(batches)} ({len(batch)} items) | "
              f"Done: {len(all_results)} | {eta_str}")

        results = annotate_batch(batch)
        if QUOTA_EXHAUSTED:
            print("  Quota exhausted. Saving progress.")
            break
        all_results.extend(results)
        time.sleep(0.3)

        if batch_num % SAVE_EVERY_BATCHES == 0:
            validated = post_validate(all_results)
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(validated, f, ensure_ascii=False, indent=2)
            print(f"  -- Saved: {len(validated)} items --")

    final = post_validate(all_results)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final, f, ensure_ascii=False, indent=2)

    elapsed_total = (time.time() - start_time) / 60
    print(f"  Done: {len(final)} items in {elapsed_total:.1f} min")
    print(f"  Saved: {output_file}")
    return len(final)


def main():
    global QUOTA_EXHAUSTED

    print("=" * 60)
    print("  SCRAPED DATA -> CLEANED + NER PIPELINE")
    print(f"  Model: {MODEL_NAME}")
    print(f"  Source: {SCRAPED_DIR}")
    print(f"  Output: {OUTPUT_DIR}")
    print("=" * 60)

    full_files = sorted([
        os.path.join(SCRAPED_DIR, f)
        for f in os.listdir(SCRAPED_DIR)
        if f.endswith("_FULL.json")
    ])

    if not full_files:
        print("ERROR: No *_FULL.json files found.")
        return

    print(f"\n  {len(full_files)} specialties:")
    for fp in full_files:
        name = os.path.basename(fp).replace("_FULL.json", "").replace("_", " ")
        with open(fp, "r", encoding="utf-8") as f:
            count = len(json.load(f))
        print(f"    - {name}: {count} items")

    total = 0
    t0 = time.time()

    for fp in full_files:
        count = process_specialty(fp)
        total += count
        if QUOTA_EXHAUSTED:
            print("\n  STOPPING: API quota exhausted. Re-run after adding credits.")
            break

    elapsed = (time.time() - t0) / 60
    print(f"\n{'='*60}")
    print(f"  PIPELINE {'STOPPED' if QUOTA_EXHAUSTED else 'COMPLETE'}!")
    print(f"  Total: {total} items | Time: {elapsed:.1f} min")
    print(f"  Output: {OUTPUT_DIR}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
