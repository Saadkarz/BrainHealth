import os
import shutil

base_dir = r"c:\Users\karzo\OneDrive\Bureau\study\Stage PFE\data\Brain"
os.chdir(base_dir)

folders = {
    "00_Final_Datasets": [
        "Cleaned_and_processed_darija_combined.json",
        "scraped_processed_combined.json"
    ],
    "01_Scraping_Scripts": [
        "requirements_scraper.txt"
    ],
    "02_Data_Processing_Scripts": [
        "clean_data_gpt.py", "clean_obgyn_gpt.py", "fix_article_titles.py", 
        "fix_darija_anomalies.py", "fix_finetune_issues.py", "fix_question_titles.py", 
        "process_darija_claude.py", "process_dataset_chatgpt.py", "process_scraped_data.py", 
        "fill_darija_titles_claude.py", "check_titles.py", "translate_specialities.py"
    ],
    "03_Evaluation_Scripts": [
        "audit_darija.py", "audit_finetune_readiness.py", "audit_quality.py", 
        "compute_nlp_metrics.py", "llm_as_a_judge.py", "llm_as_a_judge_grok.py", 
        "llm_as_a_judge_openai.py", "run_automated_eval.py"
    ],
    "04_HuggingFace_Push": [
        "push_hf.py", "push_hf_en.py"
    ],
    "05_Logs_and_Results": [
        "eval_metrics_DARIJA.csv", "eval_metrics_ENGLISH.csv", "evaluation_results_grok.json", 
        "evaluation_results_grok_en.json", "fill_darija_titles_log.txt", "grok_eval_20_log.txt", 
        "grok_eval_en_20_log.txt", "process_darija_log.txt"
    ],
    "06_Documentation_Reports": [
        "Cleaning And Formatting Medical Dataset.md", "DATASET_PIPELINE.md", "DOCUMENTATION_PFE.md", 
        "Evaluation_Report_EN_vs_Darija.md", "NLP_Metrics_Lexical_Analysis.md", "documentation_pipeline.txt"
    ]
}

# Cration des dossiers
for folder in folders.keys():
    os.makedirs(folder, exist_ok=True)

# Dplacement des fichiers spcifiques
for folder, files in folders.items():
    for f in files:
        if os.path.exists(f):
            shutil.move(f, os.path.join(folder, f))

# Dplacement des fichiers scrape_*.py qui restent
for f in os.listdir():
    if f.startswith("scrape_") and f.endswith(".py"):
        shutil.move(f, os.path.join("01_Scraping_Scripts", f))

print("Organization Complete!")
