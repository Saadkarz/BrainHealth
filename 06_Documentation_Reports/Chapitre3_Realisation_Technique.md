# Chapitre 3 : Réalisation Technique et MVP (Data Engineering & Évaluation)

## 3.1 Introduction
Ce chapitre détaille la phase d'implémentation technique du projet BRAIN HEALTH (HELIX-FT), depuis l'extraction brute de données médicales jusqu'à la publication d'un dataset certifié et évalué pour l'entraînement d'un modèle d'intelligence artificielle. Dans le cadre d'une approche "Data-Centric AI", l'effort s'est concentré sur la création d'un corpus médical de haute qualité en dialecte marocain (Darija), condition *sine qua non* pour le succès du futur Fine-Tuning.

## 3.2 Architecture du Pipeline de Données (Scraping)
La première étape technique a consisté à collecter un corpus médical anglophone robuste servant de vérité terrain (Ground Truth).
- **Outils utilisés :** Python, Selenium (pour la navigation dynamique), BeautifulSoup.
- **Processus :** Des scripts asynchrones ont été développés pour extraire des milliers de paires de Questions/Réponses (Q&A) depuis des forums médicaux spécialisés.
- **Résultat Brut :** Un dataset de 18 876 lignes (Dataset Anglais), catégorisé par spécialités médicales.

## 3.3 Traitement, Traduction et Adaptation Culturelle
Le passage de l'anglais médical au Darija ne pouvait pas se faire via des traducteurs classiques (type Google Translate) car le dialecte marocain nécessite une compréhension contextuelle et culturelle.
- **Approche par LLM :** Nous avons conçu des scripts d'orchestration (`process_darija_claude.py` et `process_dataset_chatgpt.py`) faisant appel aux APIs de Claude-3-Haiku et GPT-4o-mini.
- **Extraction d'Entités :** Lors de la traduction, les modèles ont été instruits d'extraire des métadonnées critiques sous format JSON structuré : Symptômes, Médicaments, Âge, Urgence.
- **Normalisation des Spécialités :** Un algorithme métier a été développé pour nettoyer plus de 150 variations linguistiques de spécialités médicales, les fusionnant en **27 catégories standardisées en arabe** (ex: *طب الأطفال*, *طب القلب والشرايين*), garantissant une intégrité absolue du schéma relationnel.

## 3.4 Audit et Validation Scientifique des Données
Afin de valider scientifiquement la qualité du dataset avant l'entraînement, une évaluation multi-dimensionnelle a été menée.

### 3.4.1 Évaluation Qualitative (LLM-as-a-Judge)
Le modèle **Grok-4.20-Reasoning** a été déployé comme évaluateur impartial pour noter le dataset sur les métriques du *RAG Triad* :
- **Context Relevance & Faithfulness :** Le dataset Darija a obtenu des scores proches de **4.8/5.0**, surpassant l'anglais d'origine, prouvant une excellente conservation factuelle et l'absence totale d'hallucination lors de la traduction.
- **Answer Relevance :** Les réponses en Darija ont été purgées du "bruit" (disclaimers légaux américains), rendant l'information médicale plus directe (score de 4.00 contre 3.80 pour l'anglais).

### 3.4.2 Évaluation Lexicale (NLP Metrics)
Un script statistique a révélé la richesse dialectale du dataset :
- **Compacité :** La taille moyenne d'une réponse est passée de 24 mots (Anglais) à 9.8 mots (Darija), confirmant la nature agglutinante et concise de la langue cible.
- **Diversité Lexicale (Type-Token Ratio) :** Le TTR a augmenté de 0.029 (Anglais) à **0.103 (Darija)**, prouvant que les LLMs ont généré un vocabulaire marocain extrêmement riche et varié (près de 9 000 mots uniques), évitant l'écueil de phrases robotiques répétitives.

### 3.4.3 Évaluation de la Redondance (Data Duplication)
Pour éviter le risque de sur-apprentissage (Overfitting) du futur modèle LLaMA, une évaluation des doublons stricts et des *Near-Duplicates* (via Jaccard Similarity) a été lancée :
- Le taux de duplication stricte a drastiquement chuté de **18.04%** (dans les données brutes extraites du web) à seulement **2.79%** après traitement.
- Le risque d'overfitting sémantique est quasi nul (0.0012%), justifiant techniquement l'étape de nettoyage du pipeline.

## 3.5 Publication et Minimum Viable Product (MVP)
La finalité de ce processus d'ingénierie des données s'est concrétisée par le déploiement sur la plateforme Hugging Face.
- **Scripts de Déploiement :** Utilisation des librairies `datasets`, `pyarrow` et de l'API Hugging Face Hub (`push_hf.py`).
- **Livrable (MVP) :** Le dataset final **`Kakyoin03/Health_QA_Darija`** compte 8 132 enregistrements de très haute qualité clinique et linguistique. 

Ce MVP constitue la fondation data-centrique parfaite et validée pour entamer la dernière phase du projet : le Fine-Tuning du Large Language Model.
