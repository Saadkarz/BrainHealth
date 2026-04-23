import json
import re

def tokenize(text):
    """Simple word tokenizer that handles English and Arabic/Darija"""
    return [word for word in re.findall(r'\b\w+\b', text.lower()) if word.strip()]

def compute_metrics(dataset_path, lang="EN"):
    try:
        with open(dataset_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error loading {dataset_path}: {e}")
        return None

    total_questions = 0
    total_answers = 0
    total_q_words = 0
    total_a_words = 0
    
    all_q_words = set()
    all_a_words = set()
    
    total_q_tokens = 0
    total_a_tokens = 0

    for item in data:
        q = item.get("question", "")
        a = item.get("answer", "")
        
        q_tokens = tokenize(q)
        a_tokens = tokenize(a)
        
        total_questions += 1
        total_answers += 1
        
        total_q_words += len(q_tokens)
        total_a_words += len(a_tokens)
        
        total_q_tokens += len(q_tokens)
        total_a_tokens += len(a_tokens)
        
        for w in q_tokens: all_q_words.add(w)
        for w in a_tokens: all_a_words.add(w)

    avg_q_len = total_q_words / total_questions if total_questions > 0 else 0
    avg_a_len = total_a_words / total_answers if total_answers > 0 else 0
    
    # TTR (Type-Token Ratio) = Unique Words / Total Words
    q_ttr = len(all_q_words) / total_q_tokens if total_q_tokens > 0 else 0
    a_ttr = len(all_a_words) / total_a_tokens if total_a_tokens > 0 else 0

    print(f"==========================================")
    print(f"📊 METRICS FOR DATASET: {lang}")
    print(f"==========================================")
    print(f"Total Entries : {total_questions:,}")
    print(f"--- LENGTH STATISTICS ---")
    print(f"Avg Question Length : {avg_q_len:.2f} words")
    print(f"Avg Answer Length   : {avg_a_len:.2f} words")
    print(f"--- LEXICAL RICHNESS (Vocabulary Diversity) ---")
    print(f"Unique Words in Qs  : {len(all_q_words):,}")
    print(f"Unique Words in Ans : {len(all_a_words):,}")
    print(f"Type-Token Ratio (Q): {q_ttr:.4f}")
    print(f"Type-Token Ratio (A): {a_ttr:.4f}")
    print(f"==========================================\n")

if __name__ == "__main__":
    print("Computing NLP Lexical Metrics...\n")
    compute_metrics("scraped_processed_combined.json", "ENGLISH (Baseline)")
    compute_metrics("Cleaned_and_processed_darija_combined.json", "DARIJA (Target)")
