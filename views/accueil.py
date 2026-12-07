"""
views/accueil.py
================
Page d'accueil : présentation des modules.
"""
import streamlit as st

from views import ui


def page():
    ui.bandeau("🏗️ RDM & BA Pro",
               "Application d'aide au calcul en Résistance des Matériaux et Béton Armé — "
               "conçue pour les ingénieurs, techniciens et étudiants en génie civil.",
               ["BAEL 91 rév. 99", "Eurocode 2", "Notes de calcul PDF", "PC · Tablette · Mobile"])
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        ui.carte("📐", "Calculateur RDM",
                 "Sections (rectangle, cercle, T, I) : A, G, I<sub>x</sub>, I<sub>y</sub>. "
                 "Poutres isostatiques : diagrammes V, M et flèche avec équations détaillées. "
                 "Flambement d'Euler.")
    with c2:
        ui.carte("🧱", "Béton armé — Cadres",
                 "Espacement initial S<sub>t0</sub>, conditions réglementaires, répartition de Caquot ou "
                 "parasismique (RPA / EC8), schéma de ferraillage et métré d'acier.")
    with c3:
        ui.carte("✉️", "Contact & support",
                 "Signalez une erreur de calcul, un bug ou proposez une amélioration via un email "
                 "pré-rempli.")
    st.write("")
    ui.titre_section("Comment l'utiliser ?")
    st.markdown(
        "1. Choisissez un module dans le **menu latéral** (sur mobile : bouton **›** en haut à gauche).\n"
        "2. Saisissez vos données : les résultats se mettent à jour **instantanément**.\n"
        "3. Ouvrez **« Détail du calcul »** pour suivre les équations étape par étape.\n"
        "4. Générez la **note de calcul PDF** en bas de chaque page.")
    st.info("Unités : longueurs de section en cm, portées en m, efforts en kN, contraintes en MPa.", icon="📏")
