import json, os, sys
sys.stdout.reconfigure(encoding='utf-8')

print("=== SCRAPED RAW DATA ===")
folder2 = 'scraped_data'
total2 = 0
for f in sorted(os.listdir(folder2)):
    if not f.endswith('_FULL.json'): continue
    with open(os.path.join(folder2, f), 'r', encoding='utf-8') as fh:
        d = json.load(fh)
    total2 += len(d)
    name = f.replace('_FULL.json', '')
    print(f"  {name:35s} | {len(d):6d}")
print(f"  {'TOTAL':35s} | {total2:6d}")

print("\n=== PROCESSED DATA ===")
folder = 'scraped_processed'
total = 0
for f in sorted(os.listdir(folder)):
    if not f.endswith('.json'): continue
    with open(os.path.join(folder, f), 'r', encoding='utf-8') as fh:
        d = json.load(fh)
    total += len(d)
    name = f.replace('.json', '')
    print(f"  {name:35s} | {len(d):6d}")
print(f"  {'TOTAL':35s} | {total:6d}")
