"""À lancer UNE FOIS : python import_data.py
- données NETTOYÉES (BeautifulSoup, CSV) -> tables clean_*
- données BRUTES (Web Scraper, Excel)    -> tables raw_*
Ajoute les variables Année et Mois de collecte."""
import pandas as pd
from datetime import datetime
import db

now = datetime.now()

def ajouter_date(df):
    df["annee_collecte"] = now.year   # variable « Année »
    df["mois_collecte"] = now.month   # variable « Mois »
    return df

# ---- Données nettoyées ----
CLEAN = {
    "clean_books":   "data/books_clean.csv",
    "clean_gaaraas": "data/gaaraas_clean.csv",
    "clean_motos":   "data/motos_clean.csv",
}
for table, path in CLEAN.items():
    df = pd.read_csv(path).drop_duplicates()
    if table == "clean_books":
        df = df.drop(columns=["desc"], errors="ignore")   # HTML inutile
    db.save_df(ajouter_date(df), table)
    print(f"{table} : {len(df)} lignes")

# ---- Données brutes (non nettoyées : on ne modifie rien sauf Année/Mois) ----
RAW = {
    "raw_auto":  "data/raw_auto.xlsx",
    "raw_books": "data/raw_books.xlsx",
    "raw_motos": "data/raw_motos.xlsx",
}
for table, path in RAW.items():
    df = pd.read_excel(path)
    db.save_df(ajouter_date(df), table)
    print(f"{table} : {len(df)} lignes")
