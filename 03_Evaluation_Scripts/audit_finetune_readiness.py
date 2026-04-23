"""
audit_finetune_readiness.py
===========================
Comprehensive quality audit of processed data for fine-tuning.
Checks: duplicates, length distribution, empty fields, schema issues,
entity quality, class balance, and generates a full report.
"""

import json, os, sys, re
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraped_processed")

# ==========================================
# LOAD ALL DATA
# ==========================================
all_items = []
per_file = {}

for f in sorted(os.listdir(FOLDER)):
    if not f.endswith('.json'):
        continue
    path = os.path.join(FOLDER, f)
    with open(path, 'r', encoding='utf-8') as fh:
        data = json.load(fh)
    per_file[f] = data
    all_items.extend(data)

total = len(all_items)

print("=" * 70)
print("  FINE-TUNING READINESS AUDIT")
print(f"  Files: {len(per_file)} | Total items: {total}")
print("=" * 70)

# ==========================================
# 1. FILE DISTRIBUTION
# ==========================================
print("\n1. SPECIALTY DISTRIBUTION")
print("-" * 50)
for f, data in sorted(per_file.items(), key=lambda x: -len(x[1])):
    pct = len(data) / total * 100
    bar = "#" * int(pct)
    print(f"  {f.replace('.json',''):35s} {len(data):6d} ({pct:5.1f}%) {bar}")

# ==========================================
# 2. DUPLICATES
# ==========================================
print("\n2. DUPLICATE CHECK")
print("-" * 50)
questions = [item.get('question', '') for item in all_items]
q_counts = Counter(questions)
exact_dupes = sum(1 for q, c in q_counts.items() if c > 1 and q)
dupe_items = sum(c - 1 for q, c in q_counts.items() if c > 1 and q)

# Also check context_question + answer combos
qa_pairs = [(item.get('context_question', ''), item.get('answer', '')) for item in all_items]
qa_counts = Counter(qa_pairs)
qa_dupes = sum(c - 1 for pair, c in qa_counts.items() if c > 1)

print(f"  Exact question duplicates:    {exact_dupes} unique questions appear >1 time ({dupe_items} extra items)")
print(f"  Context+Answer pair dupes:    {qa_dupes} duplicated pairs")
dupe_pct = dupe_items / total * 100
status = "OK" if dupe_pct < 5 else "WARNING"
print(f"  Duplicate rate:               {dupe_pct:.1f}% [{status}]")

# Show top dupes
if exact_dupes > 0:
    print(f"  Top 5 duplicated questions:")
    for q, c in q_counts.most_common(5):
        if c > 1:
            print(f"    [{c}x] {q[:80]}")

# ==========================================
# 3. LENGTH ANALYSIS
# ==========================================
print("\n3. LENGTH ANALYSIS")
print("-" * 50)

def len_stats(values, name):
    lengths = [len(v) for v in values]
    avg = sum(lengths) / len(lengths)
    mn = min(lengths)
    mx = max(lengths)
    too_short = sum(1 for l in lengths if l < 10)
    too_long = sum(1 for l in lengths if l > 2000)
    print(f"  {name:25s} avg={avg:6.0f}  min={mn:4d}  max={mx:5d}  <10chars={too_short}  >2000chars={too_long}")

questions_text = [item.get('question', '') for item in all_items]
contexts = [item.get('context_question', '') for item in all_items]
answers = [item.get('answer', '') for item in all_items]

len_stats(questions_text, "question")
len_stats(contexts, "context_question")
len_stats(answers, "answer")

# ==========================================
# 4. EMPTY/MISSING FIELDS
# ==========================================
print("\n4. EMPTY/MISSING FIELDS")
print("-" * 50)

fields = ['question', 'context_question', 'answer', 'language', 'urgency', 'speciality', 'article_title']
for field in fields:
    empty = sum(1 for item in all_items if not item.get(field, ''))
    pct = empty / total * 100
    status = "OK" if pct < 5 else ("WARN" if pct < 30 else "BAD")
    print(f"  {field:25s} empty: {empty:6d} ({pct:5.1f}%) [{status}]")

# ==========================================
# 5. URGENCY VALIDATION
# ==========================================
print("\n5. URGENCY VALIDATION (must be High/Moyen/Faible)")
print("-" * 50)
valid_urgency = {'High', 'Moyen', 'Faible'}
urgency_dist = Counter(item.get('urgency', '') for item in all_items)
for u, c in urgency_dist.most_common():
    valid = "OK" if u in valid_urgency else "INVALID"
    print(f"  {u:15s} {c:6d} [{valid}]")

# ==========================================
# 6. LANGUAGE CHECK
# ==========================================
print("\n6. LANGUAGE DISTRIBUTION")
print("-" * 50)
lang_dist = Counter(item.get('language', '') for item in all_items)
for l, c in lang_dist.most_common():
    print(f"  {l:15s} {c:6d}")

# ==========================================
# 7. ENTITY QUALITY
# ==========================================
print("\n7. ENTITY QUALITY")
print("-" * 50)
entity_keys = ['age', 'medicament', 'sympt', 'medical_field', 'disease', 'Test', 'Result']

# Count items with at least one entity
has_any = sum(1 for item in all_items if any(item.get('entities', {}).get(k, []) for k in entity_keys))
all_empty = total - has_any
print(f"  Items with >=1 entity:  {has_any:6d} ({has_any/total*100:.1f}%)")
print(f"  Items with NO entities: {all_empty:6d} ({all_empty/total*100:.1f}%)")

# Per-entity coverage
print(f"\n  Per-entity coverage:")
for k in entity_keys:
    has = sum(1 for item in all_items if item.get('entities', {}).get(k, []))
    total_vals = sum(len(item.get('entities', {}).get(k, [])) for item in all_items)
    print(f"    {k:15s} {has:6d} items ({has/total*100:5.1f}%)  total values: {total_vals}")

# ==========================================
# 8. GREETING RESIDUALS
# ==========================================
print("\n8. GREETING RESIDUALS IN QUESTIONS")
print("-" * 50)
greet_pattern = re.compile(r'^(hello|hi|hey|dear|good morning|good evening)\b', re.IGNORECASE)
greet_count = sum(1 for item in all_items if greet_pattern.match(item.get('question', '')))
print(f"  Questions starting with greetings: {greet_count} / {total}")

# ==========================================
# 9. ANSWER QUALITY
# ==========================================
print("\n9. ANSWER QUALITY")
print("-" * 50)
short_answers = sum(1 for item in all_items if len(item.get('answer', '').split()) < 10)
long_answers = sum(1 for item in all_items if len(item.get('answer', '').split()) > 200)
print(f"  Very short (<10 words):  {short_answers:6d} ({short_answers/total*100:.1f}%)")
print(f"  Very long  (>200 words): {long_answers:6d} ({long_answers/total*100:.1f}%)")

# ==========================================
# 10. CLASS BALANCE
# ==========================================
print("\n10. CLASS BALANCE (specialty)")
print("-" * 50)
sizes = [len(d) for d in per_file.values()]
ratio = max(sizes) / min(sizes)
print(f"  Largest:  {max(sizes):6d}")
print(f"  Smallest: {min(sizes):6d}")
print(f"  Imbalance ratio: {ratio:.1f}x")
status = "OK" if ratio < 20 else ("WARN" if ratio < 100 else "BAD - consider oversampling")
print(f"  Status: [{status}]")

# ==========================================
# VERDICT
# ==========================================
print(f"\n{'='*70}")
print("  VERDICT")
print(f"{'='*70}")

issues = []
if dupe_pct > 5:
    issues.append(f"High duplicates ({dupe_pct:.1f}%)")
if greet_count > 0:
    issues.append(f"Greeting residuals ({greet_count})")
if all_empty / total > 0.1:
    issues.append(f"Empty entities ({all_empty/total*100:.1f}%)")
if ratio > 100:
    issues.append(f"Severe class imbalance ({ratio:.0f}x)")
invalid_urg = sum(c for u, c in urgency_dist.items() if u not in valid_urgency)
if invalid_urg > 0:
    issues.append(f"Invalid urgency values ({invalid_urg})")

if not issues:
    print("  READY FOR FINE-TUNING!")
else:
    print("  ISSUES TO ADDRESS:")
    for issue in issues:
        print(f"    - {issue}")
