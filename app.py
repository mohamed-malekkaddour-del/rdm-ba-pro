"""
RDM & BA Pro — Application web d'aide au calcul en Résistance des Matériaux
et Béton Armé (BAEL 91 révisé 99 / Eurocode 2).

Lancement :
    streamlit run app.py
"""
import streamlit as st

# La configuration de page doit être le tout premier appel Streamlit.
st.set_page_config(
    page_title="RDM & BA Pro — Calcul de structures",
    page_icon=":material/architecture:",
    layout="wide",
    initial_sidebar_state="collapsed",   # navigation en haut de page (aucun menu latéral)
    menu_items={"Report a bug": "mailto:mohamed-malek.kaddour@enis.tn",
                "About": "RDM & BA Pro — aide au calcul RDM et béton armé (BAEL 91 rév. 99 / EC2)."},
)

from views import accueil, beton_arme, contact, rdm, ui  # noqa: E402

PAGES = {
    "Accueil": accueil.page,
    "Calculateur RDM": rdm.page,
    "Béton armé": beton_arme.page,
    "Contact": contact.page,
}


def main():
    ui.injecter_css()
    ui.conserver_saisies()
    choix = ui.barre_navigation(list(PAGES))
    PAGES[choix]()
    ui.pied_de_page()


if __name__ == "__main__":
    main()
