"""
views/contact.py
================
Module 3 : Contact & signalement d'erreurs.

Le formulaire ne transmet rien à un serveur : il construit un lien
« mailto: » pré-rempli que l'utilisateur ouvre dans son client de messagerie.
"""
from __future__ import annotations

import re
from urllib.parse import quote

import streamlit as st

from views import ui

MODULES = ["Calculateur RDM — Sections", "Calculateur RDM — Poutres", "Calculateur RDM — Flambement",
           "Béton armé — Cadres et étriers", "Export PDF", "Interface / affichage", "Autre"]
TYPES = ["🐞 Erreur de calcul", "⚙️ Bug technique", "💡 Suggestion d'amélioration", "❓ Question"]


def construire_mailto(nom: str, email: str, module: str, type_msg: str, description: str) -> str:
    sujet = f"[RDM & BA Pro] {type_msg.split(' ', 1)[1]} — {module}"
    corps = (f"Bonjour,\n\n"
             f"Type : {type_msg.split(' ', 1)[1]}\n"
             f"Module concerné : {module}\n"
             f"Nom : {nom}\n"
             f"Email : {email}\n\n"
             f"Description :\n{description}\n\n"
             f"---\nMessage généré depuis l'application RDM & BA Pro v{ui.APP_VERSION}")
    return f"mailto:{ui.CONTACT_EMAIL}?subject={quote(sujet)}&body={quote(corps)}"


def page():
    ui.bandeau("✉️ Contact & signalement", "Signalez une erreur de calcul, un bug technique ou proposez une "
               "amélioration : vos retours font progresser l'outil.")
    col_f, col_i = st.columns([1.6, 1], gap="large")
    with col_f:
        ui.titre_section("Formulaire")
        with st.form("form_contact", clear_on_submit=False):
            c1, c2 = st.columns(2)
            nom = c1.text_input("Nom *", placeholder="Votre nom")
            email = c2.text_input("Email *", placeholder="vous@exemple.com")
            c1, c2 = st.columns(2)
            module = c1.selectbox("Module concerné", MODULES)
            type_msg = c2.selectbox("Type de message", TYPES)
            description = st.text_area("Description du problème *", height=180,
                                       placeholder="Décrivez le problème : données saisies, résultat obtenu, "
                                                   "résultat attendu, appareil / navigateur…")
            envoyer = st.form_submit_button("📨 Préparer l'email", type="primary", **ui.PLEINE_LARGEUR)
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
                st.success("Votre message est prêt. Cliquez ci-dessous pour l'ouvrir dans votre messagerie.")
                st.link_button("📧 Ouvrir dans ma messagerie", lien, type="primary", **ui.PLEINE_LARGEUR)
                st.caption("Si rien ne s'ouvre, copiez l'adresse ci-contre et collez votre description.")
    with col_i:
        ui.titre_section("Coordonnées")
        ui.carte("📬", "Adresse de contact",
                 f'<a href="mailto:{ui.CONTACT_EMAIL}">{ui.CONTACT_EMAIL}</a>')
        st.write("")
        ui.carte("🧭", "Pour un signalement efficace",
                 "Indiquez les valeurs saisies, le résultat obtenu et celui attendu (avec la référence "
                 "réglementaire si possible). Une note PDF jointe aide beaucoup.")
