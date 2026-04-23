<div align="center">
  <h1>🧠 BRAIN HEALTH (HELIX-FT)</h1>
  <p><strong>Medical Data Engineering Pipeline & LLM Fine-Tuning Corpus (Moroccan Darija)</strong></p>
</div>

<br>

## 🚀 Project Overview

**BRAIN HEALTH** is a comprehensive Data Engineering and Machine Learning project developed as part of an engineering thesis (Projet de Fin d'Études - PFE). The primary objective is to build a highly structured, medically accurate, and culturally adapted dataset in **Moroccan Darija** to fine-tune Large Language Models (LLMs) like LLaMA-3 or Mistral to act as virtual medical assistants for Moroccan patients.

This repository contains the complete end-to-end pipeline: from web scraping to AI-driven translation, standardization, statistical NLP evaluation, and Hugging Face Hub deployment.

---

## 📁 Repository Structure

The project is structured into clear, chronological phases:

- **`00_Final_Datasets/`** 
  Contains the finalized Q&A datasets (English Baseline and Darija Target) in strictly structured JSON format, ready for model training.

- **`01_Scraping_Scripts/`** 
  Custom Python scripts (`Selenium` & `BeautifulSoup`) used to dynamically extract over 18,000 raw medical questions and answers from leading health forums (e.g., Healthgrades, iCliniq).

- **`02_Data_Processing_Scripts/`** 
  The core AI pipeline utilizing LLMs (`gpt-4o-mini`, `claude-3-haiku`) to filter noise, extract clinical entities (Symptoms, Age, Drugs), translate contextually to Moroccan Darija, and standardize over 150 medical specialties into 27 strict Arabic classes.

- **`03_Evaluation_Scripts/`** 
  Advanced Data-Centric AI validation tools:
  - **LLM-as-a-Judge**: Evaluates Faithfulness and Relevance using `Grok-4.20-Reasoning` (RAG Triad).
  - **Duplicate Detection**: Calculates strict and semantic near-duplicates (Jaccard similarity).
  - **NLP Metrics**: Computes Lexical Diversity (Type-Token Ratio) and sentence lengths.

- **`04_HuggingFace_Push/`** 
  Deployment scripts using `datasets` and `pyarrow` to push the final corpora to the Hugging Face Hub with automated Dataset Cards.

- **`06_Documentation_Reports/`** 
  In-depth evaluation reports and thesis chapter drafts detailing the project's methodology, statistical proofs, and success metrics.

---

## 📊 Dataset Evaluation Highlights

Our validation scripts prove the immense quality leap achieved during the processing phase:

1. **Overfitting Prevention (Data Diversity)**
   - English Raw Dataset: 18.04% exact duplication rate.
   - **Darija Cleaned Dataset: 2.79%** exact duplication rate. The pipeline successfully filtered repetitive noise.
2. **Lexical Richness (TTR)**
   - The Type-Token Ratio of the Darija dataset (**0.15**) is 5x higher than the English baseline, capturing the true linguistic richness of the Moroccan dialect without "robotic" repetition.
3. **Clinical Quality**
   - Grok-4.20 evaluated the Darija dataset's Medical Faithfulness at **4.65/5.0**, proving zero hallucinations during translation.

---

## 🔗 Public Datasets

The final models are open-sourced on Hugging Face:
- 🇲🇦 **Moroccan Darija**: [Kakyoin03/Health_QA_Darija](https://huggingface.co/datasets/Kakyoin03/Health_QA_Darija)
- 🇬🇧 **English Baseline**: [Kakyoin03/Health_QA_English](https://huggingface.co/datasets/Kakyoin03/Health_QA_English)

---

## ⚙️ Installation & Usage

1. Clone the repository:
   ```bash
   git clone https://github.com/Saadkarz/BrainHealth.git
   cd BrainHealth
   ```
2. Install dependencies:
   ```bash
   pip install -r 01_Scraping_Scripts/requirements_scraper.txt
   pip install sentence-transformers bert-score pandas datasets huggingface_hub
   ```
3. *(Note: All API keys (OpenAI, Anthropic, xAI, HuggingFace) have been securely redacted from the scripts. You must provide your own keys to run the data generation tools).*

---
<p align="center"><i>Developed for the engineering PFE 2026.</i></p>
