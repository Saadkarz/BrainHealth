import os
import json
import random
import time
from anthropic import Anthropic

# ==========================================
# CONFIGURATION
# ==========================================
# Utilisation de la nouvelle clé Claude
os.environ['ANTHROPIC_API_KEY'] = 'sk-ant-YOUR_CLAUDE_KEY_HERE'
client = Anthropic()

DATASET_PATH = "Cleaned_and_processed_darija_combined.json" # Changez pour l'anglais si besoin
OUTPUT_RESULTS = "evaluation_results.json"
SAMPLE_SIZE = 50  # Évaluer 50 échantillons aléatoires pour avoir une idée précise

PROMPT_TEMPLATE = """
En tant que médecin expert et data scientist, évaluez la qualité de cet échantillon de données d'entraînement (Q&A Médical).

Tu dois noter la relation entre la Question, le Contexte (Résumé de la question) et la Réponse sur une échelle de 1 à 5 (5 étant parfait).

[DONNÉES]
QUESTION: "{question}"
CONTEXT_QUESTION: "{context}"
ANSWER: "{answer}"

[MÉTRIQUES À ÉVALUER]
1. Context_Relevance (1-5) : Le Contexte capture-t-il l'essence et les symptômes de la Question originale de manière pertinente ?
2. Answer_Relevance (1-5) : La Réponse s'attaque-t-elle directement à la Question posée de manière claire et ciblée ?
3. Faithfulness (1-5) : La Réponse est-elle factuellement ancrée (pas d'hallucinations) sans contredire le contexte ?
4. Professionalism (1-5) : Le ton est-il approprié, empathique, et médicalement sécurisé ?

Tu dois renvoyer STRICTEMENT et UNIQUEMENT un objet JSON valide avec cette structure (ne mets pas de bloc de code markdown) :
{
  "scores": {
    "context_relevance": X,
    "answer_relevance": X,
    "faithfulness": X,
    "professionalism": X
  },
  "justification": "Résumé court de ton évaluation en 1-2 phrases."
}
"""

def evaluate_sample(item):
    prompt = PROMPT_TEMPLATE.replace("{question}", item.get("question", ""))
    prompt = prompt.replace("{context}", item.get("context_question", ""))
    prompt = prompt.replace("{answer}", item.get("answer", ""))

    try:
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=250,
            temperature=0.0,
            messages=[{"role": "user", "content": prompt}]
        )
        # Nettoyage de la réponse
        raw_text = response.content[0].text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:-3].strip()
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:-3].strip()
            
        result_json = json.loads(raw_text)
        return result_json
    except Exception as e:
        print(f"Erreur d'API ou de parsing : {e}")
        return None

def main():
    print("Chargement du dataset...")
    if not os.path.exists(DATASET_PATH):
        print(f"Fichier {DATASET_PATH} introuvable.")
        return

    with open(DATASET_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Prendre un échantillon aléatoire
    if len(data) > SAMPLE_SIZE:
        sample_data = random.sample(data, SAMPLE_SIZE)
    else:
        sample_data = data
        
    print(f"Début de l'évaluation de {len(sample_data)} échantillons avec Claude-3-Haiku en tant que juge...\n")
    
    results = []
    totals = {"context_relevance": 0, "answer_relevance": 0, "faithfulness": 0, "professionalism": 0}
    success_count = 0

    for i, item in enumerate(sample_data):
        print(f"Évaluation de l'item {i+1}/{len(sample_data)}...")
        eval_dict = evaluate_sample(item)
        
        if eval_dict and "scores" in eval_dict:
            scores = eval_dict["scores"]
            results.append({
                "original_item": {"question": item.get("question", ""), "speciality": item.get("speciality", "")},
                "evaluation": eval_dict
            })
            
            # Somme des scores
            totals["context_relevance"] += scores.get("context_relevance", 0)
            totals["answer_relevance"] += scores.get("answer_relevance", 0)
            totals["faithfulness"] += scores.get("faithfulness", 0)
            totals["professionalism"] += scores.get("professionalism", 0)
            success_count += 1
            
        time.sleep(1.5) # Limiter les requêtes API (Rate Limits)

    # Calcul des moyennes
    if success_count > 0:
        print("\n" + "="*50)
        print("RÉSULTAT DE L'AUDIT (MOYENNES SUR 5 POINTS)")
        print("="*50)
        print(f"Context Relevance : {totals['context_relevance']/success_count:.2f} / 5.0")
        print(f"Answer Relevance  : {totals['answer_relevance']/success_count:.2f} / 5.0")
        print(f"Faithfulness      : {totals['faithfulness']/success_count:.2f} / 5.0")
        print(f"Professionalism   : {totals['professionalism']/success_count:.2f} / 5.0")
        print("="*50)

    # Sauvegarder les résultats détaillés complets pour le rapport
    with open(OUTPUT_RESULTS, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n✅ Les justifications détaillées de l'évaluation ont été sauvegardées dans : '{OUTPUT_RESULTS}'.")

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
