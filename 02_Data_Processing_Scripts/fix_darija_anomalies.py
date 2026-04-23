import os
import json
import re
from anthropic import Anthropic

DIRECTORY = "Cleaned_and_processed_darija"
os.environ['ANTHROPIC_API_KEY'] = 'sk-ant-YOUR_CLAUDE_KEY_HERE'
client = Anthropic()

def get_latin_ratio(text):
    text = str(text) if text else ""
    if not text: return 0
    latin = len(re.findall(r'[a-zA-Z]', text))
    arabic = len(re.findall(r'[\u0600-\u06FF]', text))
    total = latin + arabic
    if total == 0: return 0
    return latin / total

def fix_with_claude(original_question, French_or_empty_context):
    prompt = f"""You are a Moroccan Darija medical assistant.
The following context_question is either in French or empty: '{French_or_empty_context}'.
The original question is: '{original_question}'.

Please provide ONLY a concise, summarized `context_question` in authentic Moroccan Darija (using Arabic script) based on the original question. Do not include quotes or any markdown tags. Just the text. Keep it under 10 words.
"""
    try:
        response = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=150,
            temperature=0.2,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text.strip()
    except Exception as e:
        print(f"API Error: {e}")
        return ""

def fix_anomalies():
    files = [f for f in os.listdir(DIRECTORY) if f.endswith(".json")]
    total_fixed = 0
    
    for filename in files:
        file_path = os.path.join(DIRECTORY, filename)
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        fixed = False
        for i, item in enumerate(data):
            context = item.get("context_question", "")
            q = item.get("question", "")
            
            # Identify
            is_empty = not context.strip()
            is_french = get_latin_ratio(context) > 0.3
            
            if is_empty or is_french:
                print(f"Fixing [{filename}] -> Old Context: '{context}'")
                new_context = fix_with_claude(q, context)
                if new_context:
                    print(f"  -> New Context: '{new_context}'")
                    data[i]["context_question"] = new_context
                    fixed = True
                    total_fixed += 1
                else:
                    print("  -> Failed to fix")
                    
        # Save back to file if any fixes were made
        if fixed:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Fixed {total_fixed} anomalies.")

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    fix_anomalies()
