# Documentation Technique — Pipeline de Données Médicales (BRAIN HEALTH / HELIX-FT)

> **Projet PFE** — Construction d'un dataset médical en Darija marocaine pour le fine-tuning d'un LLM.
> **Dépôt GitHub** : https://github.com/Youssef9393/Brain.git (branche `Saad_branch`)

---

## Table des matières

1. [Vue d'ensemble du projet](#1-vue-densemble-du-projet)
2. [Architecture du pipeline](#2-architecture-du-pipeline)
3. [Phase 1 : Scraping des données brutes](#3-phase-1--scraping-des-données-brutes)
4. [Phase 2 : Nettoyage et annotation via GPT](#4-phase-2--nettoyage-et-annotation-via-gpt)
5. [Phase 3 : Validation qualité](#5-phase-3--validation-qualité)
6. [Inventaire des données](#6-inventaire-des-données)
7. [Structure des fichiers](#7-structure-des-fichiers)
8. [Sécurité et bonnes pratiques](#8-sécurité-et-bonnes-pratiques)
9. [Commandes de référence](#9-commandes-de-référence)
10. [État d'avancement et prochaines étapes](#10-état-davancement-et-prochaines-étapes)

---

## 1. Vue d'ensemble du projet

### Objectif
Construire un **dataset médical Q&A en Darija marocaine** à partir de données médicales anglaises scrapées depuis [iCliniq.com](https://www.icliniq.com), puis les transformer via l'API OpenAI (`gpt-4o-mini`) en paires question-réponse annotées avec des entités médicales (NER), prêtes pour le fine-tuning d'un modèle de langage.

### Flux global

```
iCliniq.com (Q&A anglais)
       │
       ▼
  [Scraping Selenium]  ──►  scraped_data/*_FULL.json  (données brutes EN)
       │
       ▼
  [API gpt-4o-mini]    ──►  scraped_processed/*.json   (données annotées Darija)
       │
       ▼
  [Validation qualité] ──►  Dataset final prêt pour fine-tuning
```

---

## 2. Architecture du pipeline

Le pipeline est composé de **3 phases séquentielles** :

| Phase | Script | Entrée | Sortie | Description |
|-------|--------|--------|--------|-------------|
| **Scraping** | `scrape_specialties.py` | URLs iCliniq | `scraped_data/*_FULL.json` | Selenium avec infinite scroll |
| **Annotation** | `process_scraped_data.py` | `*_FULL.json` | `scraped_processed/*.json` | API OpenAI, traduction + NER |
| **Audit** | `audit_quality.py` | `*.json` final | Rapport console | Vérification qualité |

### Technologies utilisées

| Composant | Technologie |
|-----------|-------------|
| Scraping | Python, Selenium, BeautifulSoup, requests |
| Annotation | OpenAI API (`gpt-4o-mini`), JSON structured output |
| Validation | Python (regex, json) |
| Versioning | Git, GitHub (`Saad_branch`) |

---

## 3. Phase 1 : Scraping des données brutes

### 3.1 Scripts de scraping

#### `scrape_specialties.py` — Script principal multi-spécialités
- **Méthode** : Selenium headless Chrome + infinite scroll
- **Source** : `https://www.icliniq.com/qa/<terme-médical>`
- **Fonctionnement** :
  1. Navigue vers chaque URL de catégorie médicale
  2. Scroll infini pour charger tous les Q&A (max 500 scrolls, 2.5s pause)
  3. Collecte les URLs des Q&A individuels
  4. Pour chaque URL, extrait via la balise `<script type="application/ld+json">` (schéma QAPage) :
     - `question_patient` : question du patient
     - `answer_doctor` : réponse du médecin
     - `context_question` : résumé contextuel
     - `article_title` : liens vers articles connexes
  5. Sauvegarde progressive dans `scraped_data/<Specialty>_FULL.json`

#### `scrape_obgyn_selenium.py` — Scraper spécifique OB/GYN
- Script dédié pour la spécialité Obstétrique/Gynécologie (volume plus important)

#### `scrape_cardiology_selenium.py` — Scraper Cardiologie
- Script dédié pour la cardiologie (première spécialité scrapée)

### 3.2 Configuration du scraper

```python
CONFIG = {
    'scroll_pause': 2.5,      # Pause entre scrolls (secondes)
    'max_scrolls': 500,        # Maximum de scrolls par catégorie
    'request_delay': 0.3,      # Délai entre requêtes individuelles
    'no_change_limit': 8,      # Arrêt si aucun nouveau contenu après N scrolls
}
```

### 3.3 Format de sortie (données brutes)

```json
{
  "id": 1,
  "url": "https://www.icliniq.com/qa/dental-caries/...",
  "context_question": "Patient with continuous pain in a previously filled tooth.",
  "question_patient": "Hi doctor, I am having continuous pain in one cavity...",
  "answer_doctor": "Hello, Welcome to icliniq.com. I went through your query...",
  "specialty": "Dentistry",
  "article_title": [
    { "title": "Ranitidine", "link": "https://www.icliniq.com/articles/..." }
  ]
}
```

### 3.4 Spécialités scrapées

**11 spécialités** avec un total de **19 666 Q&A bruts** :

| Spécialité | Items bruts | Taille |
|------------|-----------|--------|
| Internal Medicine | 7 091 | 15.8 MB |
| OBGYN | 3 794 | 8.3 MB |
| Dentistry | 1 768 | 3.3 MB |
| Pediatrics | 1 735 | 3.7 MB |
| Medical Gastroenterology | 1 159 | 2.6 MB |
| Hematology | 1 130 | 2.5 MB |
| Endocrinology | 968 | 2.3 MB |
| Cardiology | 803 | 1.8 MB |
| Family Physician | 712 | 1.7 MB |
| Infertility | 377 | 0.8 MB |
| HIV/AIDS specialist | 129 | 0.3 MB |
| **TOTAL** | **19 666** | **43.1 MB** |

---

## 4. Phase 2 : Nettoyage et annotation via GPT

### 4.1 Pipeline historique (Phase 1 — CSV)

**Script** : `process_dataset_chatgpt.py`
- **Source** : Fichiers CSV dans le dossier `d/` (données d'un ancien dataset)
- **Sortie** : `processed_json/*.json`
- **Résultat** : **9 921 exemples** répartis en 23 spécialités
- **Batch fixe** : 20 items par appel API

### 4.2 Pipeline optimisé (Phase 2 — Scraped data)

**Script** : `process_scraped_data.py`
- **Source** : `scraped_data/*_FULL.json`
- **Sortie** : `scraped_processed/*.json`
- **Modèle** : `gpt-4o-mini` (OpenAI API)

#### Optimisations clés vs. ancien pipeline

| Aspect | Ancien pipeline | Nouveau pipeline |
|--------|----------------|------------------|
| Source | CSV dans `d/` | JSON dans `scraped_data/` |
| Batching | Fixe (20 items/call) | **Dynamique** (~18-19 items, basé sur tokens) |
| Tokens gaspillés | Q&A envoyés en entier | **Troncature** : Q→400 chars, A→800 chars |
| Reprise | Skip si fichier existe | + **Sauvegarde incrémentale** (toutes les 10 batches) |
| Erreurs API | 3 retries, 2s fixe | **Backoff exponentiel** (2s, 4s, 8s) |
| Quota épuisé | Continue à retry | **Arrêt immédiat** + sauvegarde |
| Monitoring | Basique | **ETA par spécialité** |

#### Configuration du pipeline

```python
MAX_INPUT_CHARS   = 20000   # ~5000 tokens d'input par batch
MAX_Q_CHARS       = 400     # Troncature question
MAX_A_CHARS       = 800     # Troncature réponse
MIN_Q_CHARS       = 30      # Minimum pour accepter une question
MIN_A_CHARS       = 30      # Minimum pour accepter une réponse
SAVE_EVERY_BATCHES = 10     # Sauvegarde incrémentale
MAX_RETRIES       = 3       # Retries par batch
```

#### Prompt d'annotation

Le prompt demande au modèle de :
1. **Réécrire la question** en Darija marocaine (naturelle, courte, comme un vrai patient)
2. **Réécrire la réponse** : claire, max 3 phrases, en Darija (script arabe UNIQUEMENT)
3. **Extraire les entités NER** : symptômes, domaine médical, niveau d'urgence
4. **Translittérer** les noms de médicaments en arabe (ex: Paracetamol → باراسيتامول)
5. **Ignorer** les items sans sens médical

#### Format de sortie annoté

```json
{
  "category": "Cardiology",
  "question_darija": "كاين شي علاج لضيق التنفس؟",
  "answer": "العلاج كيعتمد على السبب. خاص استشارة طبيب لتحديد الحالة.",
  "entities": {
    "symptoms": ["ضيق التنفس"],
    "medical_field": "الجهاز التنفسي",
    "urgency": "متوسط"
  }
}
```

#### Valeurs d'urgence
| Code | Signification |
|------|---------------|
| `منخفض` | Faible |
| `متوسط` | Moyen |
| `عالي` | Élevé |
| `طارئ` | Urgence |

### 4.3 Post-validation automatique

Chaque résultat passe par `post_validate()` qui :
- ❌ Rejette les items avec caractères latins (`[a-zA-ZÀ-ÿ]`)
- ❌ Rejette les champs vides (question ou réponse)
- ❌ Rejette les structures JSON invalides
- ✅ Normalise la structure `entities` avec valeurs par défaut

---

## 5. Phase 3 : Validation qualité

### Script : `audit_quality.py`

Vérifie l'intégrité du dataset final :
- **0% de caractères latins** dans les questions et réponses
- **0% d'entrées vides**
- **Schéma JSON uniforme** avec extraction d'entités NER
- Comptage des réponses courtes (< 5 mots) pour amélioration optionnelle

---

## 6. Inventaire des données

### 6.1 Dataset Phase 1 (CSV → processed_json/) — ✅ TERMINÉ

**9 921 exemples** en 23 spécialités :

| Spécialité | Items |
|------------|-------|
| Allergy and Immunology | 234 |
| Anesthesiology | 475 |
| Cardiology | 578 |
| Cosmetic Dermatologist | 458 |
| Dentistry | 493 |
| Dermatology | 411 |
| Diabetes Mellitus | 588 |
| Dietetics and Nutrition | 468 |
| Endocrinology | 390 |
| General Medicine | 496 |
| Gynecologists | 408 |
| Hematology | 445 |
| Infectious Diseases | 224 |
| Internal Medicine | 506 |
| Mental Health | 92 |
| Neurology | 422 |
| Oncology | 391 |
| Ophthalmologist | 488 |
| Otorhinolaryngology | 416 |
| Pediatric Medicine | 536 |
| Psychiatry | 516 |
| Respiratory diseases | 451 |
| Rheumatology and Orthopedics | 435 |

### 6.2 Dataset Phase 2 (Scraped → scraped_processed/) — ⏳ EN ATTENTE

**19 666 Q&A bruts** scrapés, **en attente de traitement API** (quota OpenAI à recharger).

---

## 7. Structure des fichiers

```
Brain/
├── scraped_data/                      # Données brutes scrapées (EN)
│   ├── Cardiology_FULL.json           # 803 items
│   ├── Dentistry_FULL.json            # 1768 items
│   ├── Endocrinology_FULL.json        # 968 items
│   ├── Family_Physician_FULL.json     # 712 items
│   ├── Hematology_FULL.json           # 1130 items
│   ├── HIV_AIDS_specialist_FULL.json  # 129 items
│   ├── Infertility_FULL.json          # 377 items
│   ├── Internal_Medicine_FULL.json    # 7091 items
│   ├── Medical_Gastroenterology_FULL.json # 1159 items
│   ├── OBGYN_FULL.json                # 3794 items
│   └── Pediatrics_FULL.json           # 1735 items
│
├── processed_json/                    # Dataset Phase 1 (Darija, annoté, PRÊT)
│   ├── Allergy and Immunology.json    # 234 items
│   ├── Cardiology.json                # 578 items
│   └── ... (23 fichiers, 9921 items total)
│
├── scraped_processed/                 # Dataset Phase 2 (Darija, annoté, EN ATTENTE)
│   └── (à remplir après recharge quota API)
│
├── scrape_specialties.py              # Scraper Selenium multi-spécialités
├── scrape_obgyn_selenium.py           # Scraper OBGYN dédié
├── scrape_cardiology_selenium.py      # Scraper Cardiology dédié
├── process_dataset_chatgpt.py         # Pipeline annotation Phase 1 (CSV)
├── process_scraped_data.py            # Pipeline annotation Phase 2 (optimisé)
├── audit_quality.py                   # Script de validation qualité
├── Readme.md                          # README du dépôt
└── DOCUMENTATION_PFE.md               # Ce fichier
```

---

## 8. Sécurité et bonnes pratiques

### Mesures appliquées

| Mesure | Détail |
|--------|--------|
| **API Key** | Jamais en dur dans le code. Chargée via `os.environ.get("OPENAI_API_KEY")` |
| **Chemins** | Tous relatifs au script via `os.path.dirname(__file__)` |
| **Emojis** | Supprimés des logs et commentaires (compatibilité encodage) |
| **`.gitignore`** | `d_backup/`, clés API, fichiers sensibles exclus du versioning |
| **Git** | Données sensibles retirées avec `git rm --cached` |

### Configuration de l'API Key

```powershell
# Windows PowerShell
$env:OPENAI_API_KEY = "sk-..."

# Linux/Mac
export OPENAI_API_KEY="sk-..."
```

---

## 9. Commandes de référence

### Scraping
```powershell
# Installer les dépendances
pip install -r requirements_scraper.txt

# Lancer le scraping (toutes spécialités configurées)
python scrape_specialties.py

# Scraping OBGYN spécifique
python scrape_obgyn_selenium.py
```

### Annotation GPT
```powershell
# Phase 1 : ancien pipeline CSV
$env:OPENAI_API_KEY = "sk-..."
python process_dataset_chatgpt.py

# Phase 2 : nouveau pipeline optimisé (scraped data)
$env:OPENAI_API_KEY = "sk-..."
python process_scraped_data.py
```

### Audit qualité
```powershell
python audit_quality.py
```

### Git
```powershell
# Push vers la branche
git add scraped_data/ scraped_processed/ process_scraped_data.py
git commit -m "Update pipeline and data"
git push -u origin Saad_branch
```

---

## 10. État d'avancement et prochaines étapes

### ✅ Complété
- [x] Scraping de 11 spécialités médicales (19 666 Q&A bruts)
- [x] Pipeline d'annotation Phase 1 (9 921 exemples Darija, 23 spécialités)
- [x] Validation qualité du dataset Phase 1 (0% latin, 0% vide)
- [x] Scripts sécurisés (API key, chemins relatifs, pas d'emojis)
- [x] Pipeline optimisé Phase 2 avec batching dynamique
- [x] Code poussé sur GitHub (`Saad_branch`)

### ⏳ En cours / À faire
- [ ] **Recharger le quota OpenAI** (~$5-10 sur [platform.openai.com/billing](https://platform.openai.com/account/billing))
- [ ] Lancer `process_scraped_data.py` pour traiter les 19 666 items scrapés
- [ ] Fusionner `processed_json/` + `scraped_processed/` en un dataset final unique
- [ ] Convertir en format JSONL pour le fine-tuning
- [ ] Lancer le fine-tuning du modèle

### Estimation des coûts API (Phase 2)

| Paramètre | Valeur |
|-----------|--------|
| Items à traiter | 19 666 |
| Batches estimés | ~1 044 |
| Tokens input/batch | ~5 000 |
| Tokens output/batch | ~3 000 |
| Coût estimé (gpt-4o-mini) | **~$3-5** |

---

> **Dernière mise à jour** : 13 avril 2026
> **Auteur pipeline** : Saad (branche `Saad_branch`)
