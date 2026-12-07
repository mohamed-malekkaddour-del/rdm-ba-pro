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

import importlib  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402


# dépendances d'abord (theme avant graphiques, ui avant les pages…)
ORDRE_RECHARGEMENT = ["core.theme", "core.sections", "core.poutres", "core.flambement", "core.ba_armatures",
                      "core.rapport", "core.graphiques", "core.graphiques_mpl", "core.constructeurs",
                      "core.pdf_export", "views.ui", "views.accueil", "views.rdm", "views.beton_arme",
                      "views.contact"]


def _recharger_modules_modifies():
    """Après une mise à jour du dépôt (git push), Streamlit Cloud relance app.py mais peut
    garder en mémoire l'ancienne version des modules core/ et views/ (AttributeError).
    Au premier passage du processus, puis à chaque fois qu'un fichier source a changé,
    on recharge ces modules (core d'abord, puis views.ui, puis les autres vues)."""
    vus = getattr(sys, "_rdm_mtimes", None)
    noms = sorted((n for n in list(sys.modules) if n.startswith(("core.", "views."))),
                  key=lambda n: ORDRE_RECHARGEMENT.index(n) if n in ORDRE_RECHARGEMENT else 99)
    mtimes = {n: os.path.getmtime(f) for n in noms
              if (f := getattr(sys.modules[n], "__file__", None)) and os.path.exists(f)}
    if vus is None or any(vus.get(n) != t for n, t in mtimes.items()):
        for n in mtimes:
            importlib.reload(sys.modules[n])
    sys._rdm_mtimes = mtimes


from views import accueil, beton_arme, contact, rdm, ui  # noqa: E402

_recharger_modules_modifies()
from views import accueil, beton_arme, contact, rdm, ui  # noqa: E402,F811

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
