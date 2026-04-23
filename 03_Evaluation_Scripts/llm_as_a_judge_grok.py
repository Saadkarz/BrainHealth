import os
import json
import random
import time
from openai import OpenAI

# ==========================================
# CONFIGURATION GROK (xAI)
# ==========================================
os.environ['XAI_API_KEY'] = 'xai-YOUR_XAI_KEY_HERE'

# Utiliser le client OpenAI avec la base_url de xAI
client = OpenAI(
    api_key=os.environ['XAI_API_KEY'],
    base_url="https://api.x.ai/v1"
)

DATASET_PATH = "scraped_processed_combined.json" 
OUTPUT_RESULTS = "evaluation_results_grok_en.json"
SAMPLE_SIZE = 20  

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

Tu dois renvoyer STRICTEMENT et UNIQUEMENT un objet JSON valide avec cette structure (pas de texte supplémentaire, pas de bloc de code markdown) :
{
  "scores": {
    "context_relevance": 5,
    "answer_relevance": 4,
    "faithfulness": 5,
    "professionalism": 5
  },
  "justification": "Résumé court de ton évaluation en 1-2 phrases."
}
"""

def evaluate_sample(item):
    prompt = PROMPT_TEMPLATE.replace("{question}", item.get("question", ""))
    prompt = prompt.replace("{context}", item.get("context_question", ""))
    prompt = prompt.replace("{answer}", item.get("answer", ""))

    try:
        response = client.chat.completions.create(
            model="grok-4.20-reasoning",
            messages=[
                {"role": "system", "content": "You must output strictly valid JSON."},
                {"role": "user", "content": prompt}
            ],
            # Reasoning models generally don't support response_format json_object directly without a standard model, 
            # but we can instruct it strictly.
            temperature=0.1
        )
        raw_text = response.choices[0].message.content.strip()
        
        # Grok reasoning models sometimes return reasoning tags, but content should be the json
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:-3].strip()
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:-3].strip()
            
        result_json = json.loads(raw_text)
        return result_json
    except Exception as e:
        print(f"Erreur d'API ou de parsing : {e}")
        # En cas d'erreur avec Grok (ex: JSON mal formaté), on retourne None
        return None

def main():
    print("Chargement du dataset...")
    if not os.path.exists(DATASET_PATH):
        print(f"Fichier {DATASET_PATH} introuvable.")
        return

    with open(DATASET_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if len(data) > SAMPLE_SIZE:
        # Seed fixe pour comparer les mêmes données
        random.seed(42)
        sample_data = random.sample(data, SAMPLE_SIZE)
    else:
        sample_data = data
        
    print(f"Début de l'évaluation de {len(sample_data)} échantillons avec Grok-4.20-Reasoning...\n")
    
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
            
            totals["context_relevance"] += scores.get("context_relevance", 0)
            totals["answer_relevance"] += scores.get("answer_relevance", 0)
            totals["faithfulness"] += scores.get("faithfulness", 0)
            totals["professionalism"] += scores.get("professionalism", 0)
            success_count += 1
            
        time.sleep(1) # Délai pour éviter le rate limit éventuel

    if success_count > 0:
        print("\n" + "="*50)
        print("RÉSULTATS DE L'AUDIT GROK (MOYENNES SUR 5 POINTS)")
        print("="*50)
        print(f"Context Relevance : {totals['context_relevance']/success_count:.2f} / 5.0")
        print(f"Answer Relevance  : {totals['answer_relevance']/success_count:.2f} / 5.0")
        print(f"Faithfulness      : {totals['faithfulness']/success_count:.2f} / 5.0")
        print(f"Professionalism   : {totals['professionalism']/success_count:.2f} / 5.0")
        print("="*50)
        print(f"Taux de succès du format JSON : {success_count}/{len(sample_data)}")

    with open(OUTPUT_RESULTS, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n✅ Les justifications détaillées ont été sauvegardées dans : '{OUTPUT_RESULTS}'.")

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
