import os
import json
import re

JSON_DIR = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain\processed_json"
LATIN = re.compile(r'[a-zA-Z]')

files = sorted([f for f in os.listdir(JSON_DIR) if f.endswith('.json')])

total_items = 0
total_latin = 0
total_empty = 0
total_no_ent = 0
total_short = 0

for f in files:
    filepath = os.path.join(JSON_DIR, f)
    with open(filepath, 'r', encoding='utf-8') as fh:
        data = json.load(fh)

    count = len(data)
    latin = 0
    empty = 0
    no_ent = 0
    short_a = 0

    for item in data:
        if not isinstance(item, dict):
            empty += 1
            continue
        q = str(item.get('question_darija', '') or '')
        a = str(item.get('answer', '') or '')
        ent = item.get('entities', {})

        if not q.strip() or not a.strip():
            empty += 1
        if LATIN.search(q) or LATIN.search(a):
            latin += 1
        if not isinstance(ent, dict) or (not ent.get('symptoms') and not ent.get('medical_field') and not ent.get('urgency')):
            no_ent += 1
        if len(a.split()) < 5:
            short_a += 1

    total_items += count
    total_latin += latin
    total_empty += empty
    total_no_ent += no_ent
    total_short += short_a

    flag = '✅' if latin == 0 and empty == 0 else '⚠️'
    print(f"{flag} {f}: {count} | latin={latin} | empty={empty} | no_ent={no_ent} | short={short_a}")

print(f"\n{'='*60}")
print(f"TOTAL: {total_items} items across {len(files)} files")
print(f"  Latin characters found: {total_latin}")
print(f"  Empty Q/A: {total_empty}")
print(f"  Missing entities: {total_no_ent}")
print(f"  Short answers (<5 words): {total_short}")
