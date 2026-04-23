import json
import time
from collections import Counter

def get_ngrams(text, n=3):
    words = text.split()
    return set(tuple(words[i:i+n]) for i in range(len(words)-n+1))

def jaccard_similarity(set1, set2):
    if not set1 or not set2: return 0.0
    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    return intersection / union

def evaluate_duplicates(filepath, lang_name):
    print(f"\n==========================================")
    print(f"🔍 ANALYSE DE DUPLICATION : {lang_name}")
    print(f"==========================================")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    total_items = len(data)
    questions = [str(item.get("question", "")).strip() for item in data]
    answers = [str(item.get("answer", "")).strip() for item in data]
    
    # 1. Exact Duplicates
    q_counts = Counter(questions)
    a_counts = Counter(answers)
    
    exact_q_dupes = sum(1 for k, v in q_counts.items() if v > 1)
    exact_a_dupes = sum(1 for k, v in a_counts.items() if v > 1)
    
    # Lignes impliquées dans des doublons exacts
    total_q_dupe_rows = sum(v for k, v in q_counts.items() if v > 1)
    
    # 2. Near Duplicates (Approximation on a subset to save time)
    # On compare les 1000 premieres questions pour avoir un % estimé
    sample_size = min(1000, total_items)
    q_sample = questions[:sample_size]
    
    near_dupes_count = 0
    # Pre-compute ngrams
    ngram_list = [get_ngrams(q) for q in q_sample]
    
    comparisons = 0
    for i in range(len(ngram_list)):
        for j in range(i+1, len(ngram_list)):
            comparisons += 1
            if jaccard_similarity(ngram_list[i], ngram_list[j]) > 0.80:
                near_dupes_count += 1
                
    near_dupe_rate = (near_dupes_count / comparisons) * 100 if comparisons > 0 else 0

    print(f"Total des lignes analysées : {total_items:,}")
    print(f"\n--- 1. Doublons Exacts (Copier-Coller) ---")
    print(f"Questions identiques : {exact_q_dupes} questions (impliquant {total_q_dupe_rows} lignes)")
    print(f"Taux de duplication stricte : {(total_q_dupe_rows / total_items) * 100:.2f}%")
    
    print(f"\n--- 2. Doublons Sémantiques (Near-Duplicates > 80% similarité) ---")
    print(f"Basé sur un échantillon de {sample_size} éléments ({comparisons:,} paires testées)")
    print(f"Paires très similaires : {near_dupes_count}")
    print(f"Taux de Near-Duplication estimé : {near_dupe_rate:.4f}%")
    
    if near_dupe_rate < 1.0 and (total_q_dupe_rows / total_items) < 5.0:
        print("\n✅ DIAGNOSTIC : Excellent ! Le dataset est hautement diversifié et ne causera pas d'Overfitting.")
    else:
        print("\n⚠️ DIAGNOSTIC : Attention, il y a beaucoup de répétitions. Un dédoublonnage est conseillé.")
    print("==========================================\n")

if __name__ == "__main__":
    start = time.time()
    # Chemins relatifs depuis la racine Brain
    evaluate_duplicates("00_Final_Datasets/Cleaned_and_processed_darija_combined.json", "DARIJA")
    evaluate_duplicates("00_Final_Datasets/scraped_processed_combined.json", "ANGLAIS")
    print(f"Terminé en {time.time() - start:.1f} secondes.")
