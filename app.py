import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
import db, scraper

st.set_page_config(page_title="Application de scraping", layout="wide")
def lire_secret(nom, defaut):
    try:
        return st.secrets[nom]
    except Exception:
        return defaut


KOBO_URL = lire_secret("KOBO_URL", "https://ee.kobotoolbox.org/x/NJF7UjzL")
GFORM_URL = lire_secret("GFORM_URL", "https://docs.google.com/forms/d/e/1FAIpQLSchyUEkQ9SAJYpx7An-KC6v9t1t4USOr4rKARrstbm5wz0Mrw/viewform?usp=header")



page = st.sidebar.radio("Navigation", ["Scraper", "Download", "Dashboard", "Évaluation"])

# ---------- 1. SCRAPER ----------
if page == "Scraper":
    st.title("Scraper des données (multi-pages)")
    url = st.text_input("URL avec {page}", "https://books.toscrape.com/catalogue/page-{page}.html")
    c1, c2 = st.columns(2)
    p1 = c1.number_input("Page début", 1, 100, 1)
    p2 = c2.number_input("Page fin", 1, 100, 3)
    item = st.text_input("Élément répété", "article.product_pod")
    titre = st.text_input("Titre", "h3 a")
    date = st.text_input("Date (optionnel)", "time")
    lien = st.text_input("Lien", "h3 a")
    if st.button("Lancer le scraping", type="primary"):
        try:
            df = scraper.scrape_pages(url, int(p1), int(p2), item, titre, date, lien)
            now = datetime.now()
            df["annee_collecte"], df["mois_collecte"] = now.year, now.month
            db.save_df(df, "scraping_live", replace=False)
            st.success(f"{len(df)} lignes collectées et enregistrées en base.")
            st.dataframe(df, use_container_width=True)
        except Exception as e:
            st.error(f"Erreur : {e}")

# ---------- 2. DOWNLOAD : données brutes ----------
elif page == "Download":
    st.title("Données brutes (Web Scraper — non nettoyées)")
    with st.expander("Ajouter un export Web Scraper (CSV)"):
        nom = st.text_input("Nom de la source", "books")
        up = st.file_uploader("CSV brut", type="csv")
        if up and st.button("Enregistrer en base"):
            raw = pd.read_csv(up)
            now = datetime.now()
            raw["annee_collecte"], raw["mois_collecte"] = now.year, now.month
            db.save_df(raw, f"raw_{nom}")
            st.success(f"{len(raw)} lignes enregistrées dans raw_{nom}")
    tables = db.list_tables("raw_")
    if not tables:
        st.info("Aucune donnée brute pour le moment.")
    else:
        t = st.selectbox("Source", tables)
        df = db.read_table(t)
        st.dataframe(df, use_container_width=True)
        st.download_button("Télécharger (CSV)", df.to_csv(index=False).encode("utf-8-sig"), f"{t}.csv", "text/csv")

# ---------- 3. DASHBOARD : données nettoyées (BeautifulSoup) ----------
elif page == "Dashboard":
    st.title("Dashboard — données nettoyées")
    tab1, tab2, tab3 = st.tabs(["Livres", "Voitures", "Motos"])

    with tab1:
        df = db.read_table("clean_books")
        if df.empty: st.info("Lancez d'abord : python import_data.py")
        else:
            cats = st.multiselect("Catégorie", sorted(df["category"].unique()))
            if cats: df = df[df["category"].isin(cats)]
            a, b, c = st.columns(3)
            a.metric("Livres", len(df)); b.metric("Prix moyen", f"{df['price'].mean():.2f} £")
            c.metric("Note moyenne", f"{df['rating'].mean():.2f} / 5")
            g1, g2 = st.columns(2)
            g1.plotly_chart(px.histogram(df, x="price", nbins=30, title="Distribution des prix"), use_container_width=True)
            g2.plotly_chart(px.histogram(df, x="rating", title="Répartition des notes"), use_container_width=True)
            top = df.groupby("category", as_index=False)["price"].mean().sort_values("price", ascending=False).head(15)
            st.plotly_chart(px.bar(top, x="category", y="price", title="Prix moyen par catégorie (top 15)"), use_container_width=True)
            st.dataframe(df, use_container_width=True)

    with tab2:
        df = db.read_table("clean_gaaraas")
        if df.empty: st.info("Lancez d'abord : python import_data.py")
        else:
            marques = st.multiselect("Marque", sorted(df["marque"].unique()))
            if marques: df = df[df["marque"].isin(marques)]
            a, b, c = st.columns(3)
            a.metric("Annonces", len(df)); b.metric("Prix moyen", f"{df['prix'].mean():,.0f} FCFA")
            c.metric("Km moyen", f"{df['kilometrage'].mean():,.0f}")
            g1, g2 = st.columns(2)
            m = df.groupby("marque", as_index=False)["prix"].mean().sort_values("prix", ascending=False)
            g1.plotly_chart(px.bar(m, x="marque", y="prix", title="Prix moyen par marque"), use_container_width=True)
            g2.plotly_chart(px.pie(df, names="boite", title="Boîte de vitesse"), use_container_width=True)
            st.plotly_chart(px.scatter(df, x="annee", y="prix", color="marque", title="Prix selon l'année du véhicule"), use_container_width=True)
            st.dataframe(df, use_container_width=True)

    with tab3:
        df = db.read_table("clean_motos")
        if df.empty: st.info("Lancez d'abord : python import_data.py")
        else:
            st.metric("Annonces", len(df))
            if df["prix"].isna().all():
                st.warning("Les prix des motos sont tous manquants dans la source.")
            n = df.groupby("marque", as_index=False).size()
            st.plotly_chart(px.bar(n, x="marque", y="size", title="Annonces par marque"), use_container_width=True)
            st.plotly_chart(px.histogram(df, x="annee", title="Année des motos"), use_container_width=True)
            st.dataframe(df, use_container_width=True)

# ---------- 4. ÉVALUATION ----------
else:
    st.title("Évaluation de l'application")
    st.link_button("Ouvrir le formulaire Kobo", KOBO_URL)
    st.link_button("Ouvrir le formulaire Google Forms", GFORM_URL)
