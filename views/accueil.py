"""
views/accueil.py
================
Tableau de bord d'accueil : présentation des modules et mode d'emploi.
"""
import streamlit as st

from views import ui

MODULES = [
    ("Module 1", "Calculateur RDM",
     "Sections rectangulaire, circulaire, en T et en I : A, G, I<sub>x</sub>, I<sub>y</sub>, W, i. "
     "Poutres isostatiques : réactions, diagrammes V et M, déformée et flèche maximale avec les équations "
     "par tronçon. Flambement d'Euler selon les conditions d'appui."),
    ("Module 2", "Béton armé — cadres et étriers",
     "Espacement initial S<sub>t0</sub> (BAEL 91 rév. 99 ou EC2), conditions réglementaires, répartition "
     "de Caquot ou parasismique (RPA 99/2003, EC8), plan de ferraillage, coupe et métré d'acier."),
    ("Module 3", "Contact / Signaler un bug",
     "Formulaire de signalement générant un email pré-rempli vers l'auteur de l'outil."),
]


def page():
    ui.titre_module("Tableau de bord", "Suite de calcul RDM & Béton armé",
                    "Outil d'aide au calcul pour ingénieurs, techniciens et étudiants en génie civil.")
    cols = st.columns(3, gap="medium")
    for col, (num, titre, texte) in zip(cols, MODULES):
        with col:
            with st.container(border=True):
                st.markdown(f"<div class='panneau-titre'>{num}</div><div style='font-weight:700;color:#1B365D;"
                            f"font-size:1.05rem;margin-bottom:.35rem'>{titre}</div>"
                            f"<div style='font-size:.9rem;color:#4B5563;line-height:1.5'>{texte}</div>",
                            unsafe_allow_html=True)
    c1, c2 = st.columns([1.3, 1], gap="medium")
    with c1:
        with st.container(border=True):
            ui.panneau_titre("Mode opératoire")
            st.markdown(
                "1. Choisissez un module dans le **menu latéral** (sur mobile : bouton **›** en haut à gauche).\n"
                "2. Saisissez les données : les résultats sont recalculés **instantanément**.\n"
                "3. Consultez le **calcul détaillé** (équations étape par étape) et les vérifications.\n"
                "4. Chaque module calculé est **mémorisé automatiquement** pour la note de calcul.\n"
                "5. Renseignez l'identification du projet puis cliquez sur "
                "**« Générer la Note de Calcul Globale (PDF) »**.")
    with c2:
        with st.container(border=True):
            ui.panneau_titre("Unités et conventions")
            ui.tableau(__import__("pandas").DataFrame({
                "Grandeur": ["Dimensions de section", "Portées, longueurs", "Efforts", "Moments",
                             "Contraintes, modules"],
                "Unité": ["cm", "m", "kN, kN/m", "kN·m", "MPa"]}))
