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
    initial_sidebar_state="auto",        # déplié sur PC, replié sur mobile
    menu_items={"Report a bug": "mailto:mohamed-malek.kaddour@enis.tn",
                "About": "RDM & BA Pro — aide au calcul RDM et béton armé (BAEL 91 rév. 99 / EC2)."},
)

from views import accueil, beton_arme, contact, rdm, ui  # noqa: E402

PAGES = {
    ":material/dashboard: Tableau de bord": accueil.page,
    ":material/straighten: Calculateur RDM": rdm.page,
    ":material/grid_on: Béton armé — Cadres": beton_arme.page,
    ":material/mail: Contact / Signaler un bug": contact.page,
}


def main():
    ui.injecter_css()
    choix, zone_note = ui.barre_laterale(list(PAGES))
    ui.entete()
    PAGES[choix]()
    if choix not in (list(PAGES)[0], list(PAGES)[-1]):
        ui.bas_de_page()                 # bouton « note globale » en bas des pages de calcul
    ui.completer_barre_laterale(zone_note)
    ui.pied_de_page()


if __name__ == "__main__":
    main()
