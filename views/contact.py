"""
views/contact.py
================
Module 3 : Contact & signalement d'erreurs.

Aucun envoi serveur : le formulaire construit un lien « mailto: » pré-rempli
(sujet + corps) que l'utilisateur ouvre dans sa messagerie.
"""
from __future__ import annotations

import re
from urllib.parse import quote

import streamlit as st

from views import ui

MODULES = ["RDM — Sections", "RDM — Poutres", "RDM — Flambement", "Béton armé — Cadres et étriers",
           "Note de calcul PDF", "Interface / affichage", "Autre"]
TYPES = ["Erreur de calcul", "Bug technique", "Suggestion d'amélioration", "Question"]


def construire_mailto(nom: str, email: str, module: str, type_msg: str, description: str) -> str:
    sujet = f"[{ui.APP_NOM}] {type_msg} — {module}"
    corps = (f"Bonjour,\n\nType : {type_msg}\nModule concerné : {module}\nNom : {nom}\nEmail : {email}\n\n"
             f"Description :\n{description}\n\n---\nMessage préparé depuis {ui.APP_NOM} v{ui.APP_VERSION}")
    return f"mailto:{ui.CONTACT_EMAIL}?subject={quote(sujet)}&body={quote(corps)}"


def page():
    ui.titre_module("Module 3 · Support", "Contact / Signaler un bug",
                    "Signalez une erreur de calcul, un bug technique ou proposez une amélioration.")
    col_f, col_i = st.columns([1.7, 1], gap="medium")
    with col_f:
        with st.container(border=True):
            ui.panneau_titre("Formulaire de signalement")
            with st.form("form_contact", border=False):
                c1, c2 = st.columns(2)
                nom = c1.text_input("Nom *", placeholder="Votre nom")
                email = c2.text_input("Email *", placeholder="vous@exemple.com")
                c1, c2 = st.columns(2)
                module = c1.selectbox("Module concerné", MODULES)
                type_msg = c2.selectbox("Type de message", TYPES)
                description = st.text_area("Description du problème *", height=180,
                                           placeholder="Données saisies, résultat obtenu, résultat attendu "
                                                       "(avec la référence réglementaire si possible), appareil…")
                envoyer = st.form_submit_button("Préparer l'email", type="primary", **ui.PLEINE_LARGEUR)
            if envoyer:
                erreurs = []
                if not nom.strip():
                    erreurs.append("le nom")
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
                    erreurs.append("une adresse email valide")
                if len(description.strip()) < 10:
                    erreurs.append("une description (10 caractères minimum)")
                if erreurs:
                    st.error("Merci de renseigner : " + ", ".join(erreurs) + ".")
                else:
                    lien = construire_mailto(nom.strip(), email.strip(), module, type_msg, description.strip())
                    st.success("Message prêt : ouvrez-le dans votre messagerie puis envoyez-le.")
                    st.link_button("Ouvrir dans ma messagerie", lien, type="primary", icon=":material/mail:",
                                   **ui.PLEINE_LARGEUR)
    with col_i:
        with st.container(border=True):
            ui.panneau_titre("Coordonnées")
            st.markdown(f"**Adresse de contact**  \n[{ui.CONTACT_EMAIL}](mailto:{ui.CONTACT_EMAIL})")
        with st.container(border=True):
            ui.panneau_titre("Pour un signalement efficace")
            st.markdown("- valeurs saisies et module utilisé ;\n- résultat obtenu et résultat attendu ;\n"
                        "- référence réglementaire (article BAEL / EC2) ;\n"
                        "- si possible, la note de calcul PDF en pièce jointe.")
