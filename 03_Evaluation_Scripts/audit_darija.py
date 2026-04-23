import os
import json
import re

DIRECTORY = "Cleaned_and_processed_darija"

# List of suspicious words/roots to flag.
# Includes bad words and words often confused (e.g. Klawi (kidneys) vs Qlawi)
SUSPICIOUS_WORDS = [
    
]

suspicious_pattern = re.compile('|'.join(SUSPICIOUS_WORDS), re.IGNORECASE)

# To check if there's too much non-Arabic text (like English or French left over)
def get_latin_ratio(text):
    text = str(text) if text else ""
    if not text: return 0
    latin_chars = len(re.findall(r'[a-zA-Z]', text))
    # Count Arabic/Darija characters
    arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
    total_letters = latin_chars + arabic_chars
    if total_letters == 0: return 0
    return latin_chars / total_letters

def audit_dataset():
    files = [f for f in os.listdir(DIRECTORY) if f.endswith(".json")]
    
    total_items = 0
    suspicious_flags = []
    high_latin_flags = []
    empty_fields = []
    
    for filename in files:
        file_path = os.path.join(DIRECTORY, filename)
        with open(file_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except Exception as e:
                print(f"Error reading {filename}: {e}")
                continue
                
        for idx, item in enumerate(data):
            total_items += 1
            
            # Fields to check
            fields_to_check = {
                "question": item.get("question", ""),
                "context_question": item.get("context_question", ""),
                "answer": item.get("answer", "")
            }
            
            for field_name, text in fields_to_check.items():
                if not text:
                    empty_fields.append((filename, idx, field_name))
                    continue
                    
                # 1. Suspicious word check
                matches = suspicious_pattern.findall(str(text))
                if matches:
                    suspicious_flags.append({
                        "file": filename,
                        "idx": idx,
                        "field": field_name,
                        "matches": matches,
                        "text": text[:100] + "..." # snippet
                    })
                
                # 2. Foreign language check
                latin_ratio = get_latin_ratio(text)
                if latin_ratio > 0.3: # If more than 30% of the letters are Latin
                    high_latin_flags.append({
                        "file": filename,
                        "idx": idx,
                        "field": field_name,
                        "ratio": latin_ratio,
                        "text": text[:50] + "..."
                    })

    # REPORT
    print("="*60)
    print(f"AUDIT REPORT FOR {DIRECTORY}")
    print(f"Total items scanned: {total_items}")
    print("="*60)
    
    print(f"\n[1] SUSPICIOUS DARIJA WORDS FOUND: {len(suspicious_flags)}")
    if suspicious_flags:
        for flag in suspicious_flags[:20]: # show up to 20
            print(f"  - {flag['file']} [Idx: {flag['idx']}, Field: {flag['field']}]")
            print(f"    Matches: {flag['matches']}")
            print(f"    Text: {flag['text']}")
        if len(suspicious_flags) > 20:
            print(f"    ... and {len(suspicious_flags) - 20} more.")
            
    print(f"\n[2] POTENTIAL FOREIGN LANGUAGE (High Latin char ratio): {len(high_latin_flags)}")
    if high_latin_flags:
        for flag in high_latin_flags[:20]:
            print(f"  - {flag['file']} [Idx: {flag['idx']}, Field: {flag['field']}] (Latin ratio: {flag['ratio']:.2f})")
            print(f"    Text: {flag['text']}")
        if len(high_latin_flags) > 20:
             print(f"    ... and {len(high_latin_flags) - 20} more.")
             
    print(f"\n[3] EMPTY FIELDS FOUND: {len(empty_fields)}")
    if empty_fields:
       for flag in empty_fields[:10]:
           print(f"  - {flag[0]} [Idx: {flag[1]}] -> Empty: {flag[2]}")

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    audit_dataset()
