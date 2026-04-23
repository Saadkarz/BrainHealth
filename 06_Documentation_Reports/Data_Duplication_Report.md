# Évaluation de la Diversité des Données (Data Duplication & Overfitting Risk)

## 1. Objectif de l'Analyse
Dans le cadre de l'approche "Data-Centric AI", la qualité des données d'entraînement est plus importante que leur quantité. L'un des risques majeurs lors du fine-tuning d'un Large Language Model (LLM) est le "Sur-apprentissage" (Overfitting), qui survient lorsque le dataset contient un grand nombre d'exemples identiques ou quasi identiques. Le modèle risque alors de mémoriser les réponses par cœur au lieu de développer une capacité de généralisation.

Cette section évalue mathématiquement le taux de duplication (stricte et sémantique) entre le dataset source anglophone et le dataset cible traduit en Darija.

## 2. Méthodologie
L'analyse a été réalisée en mesurant deux niveaux de redondance :
1. **Doublons Stricts :** Détection des correspondances exactes (copier-coller) sur les champs des questions et des réponses.
2. **Doublons Sémantiques (Near-Duplicates) :** Évaluation des similarités profondes entre les chaînes de caractères (calcul de l'indice de Jaccard sur des N-grammes) pour identifier les questions reformulées partageant plus de 80% de similarité.

## 3. Résultats Comparatifs

| Métrique de Diversité | Dataset Anglais (Brut) | Dataset Darija (Nettoyé) | Évolution |
| :--- | :---: | :---: | :---: |
| **Volume Total Analysé** | 18 876 lignes | 8 132 lignes | - 56.9% |
| **Taux de Duplication Stricte** | **18.04%** | **2.79%** | **- 84.5%** |
| **Questions Identiques** | 1 635 | 103 | |
| **Taux de Near-Duplication (>80%)** | 0.0006% | 0.0012% | Très Faible |

## 4. Analyse et Interprétation pour le Fine-Tuning

### Le Filtrage Naturel du Bruit
Les résultats démontrent que le dataset anglais d'origine, issu du web scraping médical, souffrait d'un problème structurel majeur : **près de 1/5ème de la base de données (18.04%) était constituée de doublons stricts.** Entraîner un modèle directement sur ces données aurait immanquablement causé un biais statistique et un overfitting sévère.

### La Validation du Pipeline de Nettoyage
Le processus de traitement, de traduction et d'adaptation via LLM (`gpt-4o-mini` / `claude-3-haiku`) a joué un rôle de **filtre de haute précision**. En consolidant et en traduisant les concepts, le pipeline a non seulement généré des réponses en dialecte marocain, mais a implicitement purgé les données de leur redondance. 

Le taux de duplication finale du dataset Darija chute à un excellent **2.79%**, certifiant que la base de données de 8 132 lignes offre une densité d'information et une diversité exceptionnelles. 

### Conclusion
La base `Health_QA_Darija` est validée comme étant saine, hautement diversifiée, et exempte de redondance nocive. Elle respecte les normes de qualité requises pour amorcer l'étape d'entraînement par transfert (Fine-Tuning) sans risque de mémorisation intempestive.
