"""
Data Cleaning for Obstetrics & Gynecology - GPT-4o-mini
========================================================
Cleans OBGYN Q&A data for Llama/Mistral finetuning.
"""

import os
import json
import time
from datetime import datetime
from openai import OpenAI

# ==========================================
# CONFIGURATION
# ==========================================
INPUT_FILE = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\scraped_data\OBGYN_FULL.json"
OUTPUT_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\processed_json"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "OBGYN_CLEANED.json")
OUTPUT_JSONL = os.path.join(OUTPUT_DIR, "OBGYN_finetune.jsonl")

API_KEY = os.getenv("OPENAI_API_KEY", "sk-YOUR_OPENAI_KEY_HERE")

CONFIG = {
    'model': 'gpt-4o-mini',
    'batch_size': 5,
    'delay_between_calls': 1,
    'max_retries': 3,
    'max_question_tokens': 800,
    'max_answer_tokens': 1200,
}

os.makedirs(OUTPUT_DIR, exist_ok=True)


def count_tokens(text):
    if not text:
        return 0
    return len(text) // 4


def truncate_text(text, max_tokens):
    if not text or count_tokens(text) <= max_tokens:
        return text
    
    char_limit = max_tokens * 4
    truncated = text[:char_limit]
    
    for end in ['. ', '? ', '! ']:
        last_idx = truncated.rfind(end)
        if last_idx > len(truncated) * 0.7:
            return truncated[:last_idx + 1].strip()
    
    return truncated.strip() + "..."


CLEANING_PROMPT = """You are a medical data quality specialist for Obstetrics & Gynecology. Clean and CONDENSE this medical Q&A data for AI finetuning.

IMPORTANT: Keep responses CONCISE:
- context_question: 1-2 sentences max (under 50 words)
- question_patient: Essential medical info only (under 200 words)
- answer_doctor: Key medical advice only (under 300 words)

For each Q&A item:

1. **context_question**: One clear sentence summarizing the main OB/GYN concern.

2. **question_patient**: 
   - Remove ALL greetings
   - Remove emotional padding, keep only medical facts
   - Keep: symptoms, age, menstrual info, medications, test results, pregnancy details
   - Remove: excessive backstory

3. **answer_doctor**: 
   - Remove ALL greetings and promotional content
   - Keep ONLY: diagnosis, medical advice, treatment, medications
   - Be direct and professional

Return ONLY valid JSON array with cleaned data.

Input:
{data}"""


class DataCleaner:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)
        self.stats = {'processed': 0, 'errors': 0, 'tokens_used': 0, 'truncated': 0}
    
    def clean_batch(self, batch):
        simplified_batch = []
        for item in batch:
            simplified_batch.append({
                'id': item['id'],
                'context_question': item.get('context_question', ''),
                'question_patient': item.get('question_patient', '')[:3000],
                'answer_doctor': item.get('answer_doctor', '')[:4000],
            })
        
        prompt = CLEANING_PROMPT.format(data=json.dumps(simplified_batch, ensure_ascii=False))
        
        for attempt in range(CONFIG['max_retries']):
            try:
                response = self.client.chat.completions.create(
                    model=CONFIG['model'],
                    messages=[
                        {"role": "system", "content": "You are a medical data cleaning specialist for OB/GYN. Return only valid JSON. Be CONCISE."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=4000,
                )
                
                self.stats['tokens_used'] += response.usage.total_tokens
                content = response.choices[0].message.content.strip()
                
                if content.startswith('```'):
                    content = content.split('\n', 1)[1]
                    content = content.rsplit('```', 1)[0]
                
                return json.loads(content)
                
            except json.JSONDecodeError:
                print(f"      ⚠️ JSON error (attempt {attempt + 1})")
                if attempt == CONFIG['max_retries'] - 1:
                    return None
            except Exception as e:
                print(f"      ⚠️ API error (attempt {attempt + 1}): {str(e)[:50]}")
                if attempt == CONFIG['max_retries'] - 1:
                    return None
                time.sleep(2)
        
        return None
    
    def enforce_token_limits(self, item):
        q = item.get('question_patient', '')
        a = item.get('answer_doctor', '')
        
        if count_tokens(q) > CONFIG['max_question_tokens']:
            item['question_patient'] = truncate_text(q, CONFIG['max_question_tokens'])
            self.stats['truncated'] += 1
        
        if count_tokens(a) > CONFIG['max_answer_tokens']:
            item['answer_doctor'] = truncate_text(a, CONFIG['max_answer_tokens'])
            self.stats['truncated'] += 1
        
        return item
    
    def merge_cleaned_data(self, original_batch, cleaned_batch):
        if not cleaned_batch:
            return original_batch
        
        cleaned_dict = {item['id']: item for item in cleaned_batch}
        
        merged = []
        for original in original_batch:
            item_id = original['id']
            if item_id in cleaned_dict:
                cleaned = cleaned_dict[item_id]
                item = {
                    'id': original['id'],
                    'url': original.get('url', ''),
                    'context_question': cleaned.get('context_question', original.get('context_question', '')),
                    'question_patient': cleaned.get('question_patient', original.get('question_patient', '')),
                    'answer_doctor': cleaned.get('answer_doctor', original.get('answer_doctor', '')),
                    'specialty': original.get('specialty', 'Obstetrics and Gynecology'),
                    'article_title': original.get('article_title', []),
                }
                item = self.enforce_token_limits(item)
                merged.append(item)
            else:
                merged.append(original)
        
        return merged
    
    def save_jsonl(self, data, output_file):
        print(f"\n📄 Saving JSONL for finetuning...")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            for item in data:
                articles_text = ""
                if item.get('article_title'):
                    articles_text = "\n\nReferences:\n" + "\n".join(
                        f"- {a['title']}: {a['link']}" for a in item['article_title']
                    )
                
                example = {
                    "instruction": f"You are a medical assistant specializing in {item.get('specialty', 'Obstetrics and Gynecology')}. Answer the patient's question professionally.",
                    "input": item.get('question_patient', ''),
                    "output": item.get('answer_doctor', '') + articles_text,
                }
                f.write(json.dumps(example, ensure_ascii=False) + '\n')
        
        print(f"✅ Saved {len(data)} examples to {output_file}")
    
    def process_file(self, input_file, output_file):
        print("\n" + "="*60)
        print("🧹 Data Cleaning - Obstetrics & Gynecology")
        print("="*60)
        print(f"Input: {input_file}")
        print(f"Output: {output_file}")
        print()
        
        print("📂 Loading data...")
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        total_items = len(data)
        print(f"✅ Loaded {total_items} Q&A items")
        
        cleaned_data = []
        batch_count = (total_items + CONFIG['batch_size'] - 1) // CONFIG['batch_size']
        
        print(f"\n🔄 Processing {batch_count} batches...")
        print("-"*60)
        
        for i in range(0, total_items, CONFIG['batch_size']):
            batch_num = i // CONFIG['batch_size'] + 1
            batch = data[i:i + CONFIG['batch_size']]
            
            print(f"  Batch {batch_num}/{batch_count}...", end=" ", flush=True)
            
            cleaned_batch = self.clean_batch(batch)
            
            if cleaned_batch:
                merged = self.merge_cleaned_data(batch, cleaned_batch)
                cleaned_data.extend(merged)
                self.stats['processed'] += len(batch)
                print(f"✅")
            else:
                cleaned_data.extend(batch)
                self.stats['errors'] += len(batch)
                print(f"⚠️")
            
            if batch_num % 10 == 0:
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
                print(f"      💾 Saved ({len(cleaned_data)} items)")
            
            time.sleep(CONFIG['delay_between_calls'])
        
        # Save JSON
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        
        # Save JSONL
        self.save_jsonl(cleaned_data, OUTPUT_JSONL)
        
        # Summary
        print("\n" + "="*60)
        print("✅ CLEANING COMPLETE!")
        print("="*60)
        print(f"   Items processed: {self.stats['processed']}")
        print(f"   Errors: {self.stats['errors']}")
        print(f"   Truncated: {self.stats['truncated']}")
        print(f"   API tokens: {self.stats['tokens_used']}")
        print(f"   Cost: ~${self.stats['tokens_used'] * 0.00015:.4f}")
        print(f"\n📁 Output files:")
        print(f"   {output_file}")
        print(f"   {OUTPUT_JSONL}")


def main():
    if "YOUR_API_KEY" in API_KEY:
        print("❌ Please set your OpenAI API key!")
        return
    
    cleaner = DataCleaner(API_KEY)
    cleaner.process_file(INPUT_FILE, OUTPUT_FILE)


if __name__ == "__main__":
    main()
