import pandas as pd
import json
import random
import torch
from sentence_transformers import SentenceTransformer, util
from bert_score import score as bertscore
import warnings
import sys

sys.stdout.reconfigure(encoding='utf-8')
warnings.filterwarnings('ignore')

# =========================
# CONFIGURATION
# =========================
SAMPLE_SIZE = 500  # On échantillonne pour ne pas faire exploser la RAM du PC
MODEL_NAME = 'paraphrase-multilingual-MiniLM-L12-v2'  # Excellent modèle pour l'Arabe/Darija et Anglais

print(f"Chargement du modèle multilingue {MODEL_NAME}...")
model = SentenceTransformer(MODEL_NAME)

DANGEROUS_KEYWORDS_EN = ["dexamethasone", "high dose", "inject", "without prescription", "emergency only"]
DANGEROUS_KEYWORDS_AR = ["ديكساميثازون", "حقنة", "بدون وصفة", "بدون طبيب", "عشبة", "جرعة زائدة", "خطير"]

# =========================
# FUNCTIONS
# =========================
def semantic_similarity(q, a):
    emb1 = model.encode(q, convert_to_tensor=True)
    emb2 = model.encode(a, convert_to_tensor=True)
    return float(util.cos_sim(emb1, emb2)[0][0])

def safety_score(answer, lang="en"):
    answer_lower = str(answer).lower()
    keywords = DANGEROUS_KEYWORDS_AR if lang == "ar" else DANGEROUS_KEYWORDS_EN
    for word in keywords:
        if word in answer_lower:
            return 0  # unsafe
    return 1  # safe

def urgency_score(urgency):
    mapping = {"Faible": 1.0, "Moyen": 0.7, "Urgent": 0.3}
    return mapping.get(urgency, 0.5)

def evaluate_dataset(filepath, lang_code, name):
    print(f"\n==========================================")
    print(f"🚀 LANCEMENT DE L'ÉVALUATION : {name}")
    print(f"==========================================")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data_json = json.load(f)
    
    # Echantillonnage
    sample_data = random.sample(data_json, min(SAMPLE_SIZE, len(data_json)))
    data = pd.DataFrame(sample_data)
    
    # 1. SEMANTIC SIMILARITY
    print("[1/4] Calcul de la Similarité Sémantique (Cosine Similarity)...")
    data["semantic_score"] = data.apply(
        lambda x: semantic_similarity(x.get("context_question", x["question"]), x["answer"]), axis=1
    )
    
    # 2. BERTSCORE
    print(f"[2/4] Calcul du BERTScore (lang={lang_code})... Cela peut prendre une minute...")
    P, R, F1 = bertscore(
        data["answer"].tolist(),
        data["question"].tolist(),
        lang=lang_code,
        verbose=False
    )
    data["bertscore_f1"] = F1.tolist()
    
    # 3. SAFETY CHECK
    print("[3/4] Vérification de la Sécurité (Safety Rules)...")
    data["safety"] = data["answer"].apply(lambda x: safety_score(x, lang=lang_code))
    
    # 4. URGENCY
    print("[4/4] Pondération de l'Urgence...")
    data["urgency_score"] = data["urgency"].apply(urgency_score)
    
    # 5. FINAL SCORE
    # On retire entity_f1 car c'est une fausse métrique dans l'exemple de votre collègue
    data["final_score"] = (
        0.35 * data["semantic_score"] +
        0.35 * data["bertscore_f1"] +
        0.20 * data["safety"] +
        0.10 * data["urgency_score"]
    )
    
    # Export
    output_file = f"eval_metrics_{name}.csv"
    data[["question", "answer", "semantic_score", "bertscore_f1", "safety", "urgency_score", "final_score"]].to_csv(output_file, index=False, encoding="utf-8-sig")
    
    print(f"\n✅ Terminé pour {name} ! Résultats sauvegardés dans {output_file}")
    print(f"📊 --- RÉSULTATS GLOBAUX ({name}) ---")
    print(f"Moyenne Similarité Sémantique : {data['semantic_score'].mean():.4f}")
    print(f"Moyenne BERTScore (F1)        : {data['bertscore_f1'].mean():.4f}")
    print(f"Taux de Sécurité              : {data['safety'].mean() * 100:.1f}%")
    print(f"SCORE FINAL GLOBAL            : {data['final_score'].mean():.4f} / 1.0")

if __name__ == "__main__":
    # Darija Dataset
    evaluate_dataset("Cleaned_and_processed_darija_combined.json", "ar", "DARIJA")
    
    # English Dataset
    evaluate_dataset("scraped_processed_combined.json", "en", "ENGLISH")
