"""
RDM & BA Pro — Application web d'aide au calcul en Résistance des Matériaux
et Béton Armé (BAEL 91 révisé 99 / Eurocode 2).

Lancement :
    streamlit run app.py
"""
import streamlit as st

# La configuration de page doit être le premier appel Streamlit
st.set_page_config(
    page_title="RDM & BA Pro — Aide au calcul",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="auto",   # déplié sur PC, replié sur mobile
    menu_items={
        "Report a bug": "mailto:mohamed-malek.kaddour@enis.tn",
        "About": "RDM & BA Pro — outil d'aide au calcul RDM et béton armé (BAEL 91 / EC2).",
    },
)

from views import accueil, beton_arme, contact, rdm, ui  # noqa: E402

PAGES = {
    "🏠 Accueil": accueil.page,
    "📐 Calculateur RDM": rdm.page,
    "🧱 Béton armé — Cadres": beton_arme.page,
    "✉️ Contact / Signaler un bug": contact.page,
}


def main():
    ui.injecter_css()
    choix = ui.barre_laterale(list(PAGES))
    PAGES[choix]()
    ui.pied_de_page()


if __name__ == "__main__":
    main()
