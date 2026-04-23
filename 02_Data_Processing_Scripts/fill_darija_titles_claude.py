"""
fill_darija_titles_claude.py
============================
Fills empty 'article_title' fields in Darija QA datasets with context-accurate Darija titles
using Anthropic's Claude.
"""

import os
import json
import time
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from anthropic import Anthropic, RateLimitError, APIError

sys.stdout.reconfigure(encoding='utf-8')

# Authentication
os.environ['ANTHROPIC_API_KEY'] = 'sk-ant-YOUR_CLAUDE_KEY_HERE'
client = Anthropic()

DIRECTORY = "Cleaned_and_processed_darija"

SYSTEM_PROMPT = """You are an expert medical writer specializing in Moroccan Darija.
Your task is to read a list of medical Question & Answer pairs, and for each pair, generate a short, accurate, and professional "Article Title" in Moroccan Darija (e.g., "علاج حساسية العين", "أسباب آلام الغضروف", "تشخيص السكري عند الأطفال").

RULES:
- Provide exactly ONE title per item.
- The title must be in Moroccan Darija (or standard Arabic understood in Morocco).
- Keep it concise (2-6 words).
- You MUST output ONLY a valid JSON array of strings in the exact same order as the input. Do not wrap in markdown tags like ```json.
Example output:
[
  "علاج حساسية العين والدموع",
  "أسباب ألم المفاصل في الصباح"
]
"""

def process_batch(batch_items, max_retries=3):
    # Formulate prompt from items
    input_list = [{"q": item.get('context_question', ''), "a": item.get('answer', '')} for item in batch_items]
    user_content = json.dumps(input_list, ensure_ascii=False)
    
    batch_prompt = f"Please read these {len(batch_items)} items and provide a JSON array of precisely {len(batch_items)} strings representing their article titles:\nINPUT:\n{user_content}"
    
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                temperature=0.3,
                system=SYSTEM_PROMPT,
                messages=[
                    {"role": "user", "content": batch_prompt},
                    {"role": "assistant", "content": "["}
                ]
            )
            raw_text = "[" + response.content[0].text
            
            # Simple cleanup
            raw_text = raw_text.strip()
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3].strip()
            
            parsed = json.loads(raw_text)
            if isinstance(parsed, list) and len(parsed) == len(batch_items):
                time.sleep(2) # Small sleep to avoid strict 10k TPM limit
                return parsed
            else:
                print(f"Warning: Expected {len(batch_items)} titles, got {len(parsed) if isinstance(parsed, list) else 'non-list'}. Retrying...")
                # let it fall to exception and retry
                time.sleep(3)
                
        except (RateLimitError, APIError) as e:
            print(f"API Error (Attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep((attempt + 2) * 5)
        except Exception as e:
            print(f"Processing Error (Attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep((attempt + 2) * 2)

    return [""] * len(batch_items) # fallback to empty strings if it fails completely

def process_file(filename):
    file_path = os.path.join(DIRECTORY, filename)
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Identify items that need processing
    indices_to_process = [i for i, item in enumerate(data) if not item.get("article_title")]
    
    if not indices_to_process:
        print(f"[{filename}] Finished (All items have titles). Skipping.")
        return 0
        
    print(f"[{filename}] Generating titles for {len(indices_to_process)} items...")
    
    BATCH_SIZE = 15
    batches = [indices_to_process[i:i+BATCH_SIZE] for i in range(0, len(indices_to_process), BATCH_SIZE)]
    
    # Process sequentially or with minimal concurrency to avoid TPM limits easily
    updated_count = 0
    with ThreadPoolExecutor(max_workers=2) as executor:
        future_to_batch = {executor.submit(process_batch, [data[idx] for idx in batch]): batch for batch in batches}
        for future in as_completed(future_to_batch):
            batch_indices = future_to_batch[future]
            res = future.result()
            
            # Map back to original data
            for idx, title in zip(batch_indices, res):
                if title:
                    data[idx]["article_title"] = title
                    updated_count += 1
            
            print(f"  [{filename}] Progress: {updated_count}/{len(indices_to_process)} titles filled...", flush=True)
            
            # Incremental save
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
    return updated_count

def main():
    files = [f for f in os.listdir(DIRECTORY) if f.endswith(".json")]
    print(f"Found {len(files)} files in {DIRECTORY}.")
    
    total = 0
    for file in files:
        count = process_file(file)
        total += count
        
    print("=" * 60)
    print(f"DONE! Total titles filled: {total}")
    print("=" * 60)

if __name__ == "__main__":
    main()
