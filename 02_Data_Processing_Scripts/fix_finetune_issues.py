"""
fix_finetune_issues.py
======================
Fixes the 3 issues found by the audit:
1. Remove duplicate questions (keep first occurrence)
2. Remove remaining greeting residuals
3. Normalize language field (en -> English)
"""

import json, os, sys, re
from collections import OrderedDict
sys.stdout.reconfigure(encoding='utf-8')

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraped_processed")

# Extended greeting patterns
GREET_PATTERN = re.compile(
    r'^(hello|hi|hey|dear|good\s+(morning|evening|afternoon|day)|greetings)[,.\s!]*'
    r'(doctor|dr|doc|sir|madam|mam)?[,.\s!]*',
    re.IGNORECASE
)

total_dupes_removed = 0
total_greet_fixed = 0
total_lang_fixed = 0

for fname in sorted(os.listdir(FOLDER)):
    if not fname.endswith('.json'):
        continue
    path = os.path.join(FOLDER, fname)
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    original_count = len(data)
    
    # --- Fix 1: Remove duplicates (by question text) ---
    seen_questions = set()
    deduped = []
    dupes = 0
    for item in data:
        q = item.get('question', '').strip().lower()
        if q in seen_questions:
            dupes += 1
            continue
        seen_questions.add(q)
        deduped.append(item)
    
    # --- Fix 2: Remove greeting residuals ---
    greet_fixed = 0
    for item in deduped:
        q = item.get('question', '')
        cleaned = GREET_PATTERN.sub('', q).strip()
        if cleaned and cleaned[0].islower():
            cleaned = cleaned[0].upper() + cleaned[1:]
        if cleaned != q:
            item['question'] = cleaned
            greet_fixed += 1
    
    # --- Fix 3: Normalize language ---
    lang_fixed = 0
    for item in deduped:
        lang = item.get('language', '')
        if lang.lower() in ('en', 'eng'):
            item['language'] = 'English'
            lang_fixed += 1
    
    # Save
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(deduped, f, ensure_ascii=False, indent=2)
    
    total_dupes_removed += dupes
    total_greet_fixed += greet_fixed
    total_lang_fixed += lang_fixed
    
    name = fname.replace('.json', '')
    print(f"  {name:35s} {original_count:5d} -> {len(deduped):5d} (dupes:{dupes}, greet:{greet_fixed}, lang:{lang_fixed})")

print(f"\n  TOTALS:")
print(f"    Duplicates removed:   {total_dupes_removed}")
print(f"    Greetings fixed:      {total_greet_fixed}")
print(f"    Language normalized:  {total_lang_fixed}")
