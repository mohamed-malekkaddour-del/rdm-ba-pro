"""
views/contact.py
================
Module 3 : Contact & signalement d'erreurs.

Aucun envoi serveur : le formulaire prépare un message pré-rempli (sujet + corps).
Le lien « mailto: » seul est peu fiable (il ne fait rien si aucune application de
messagerie n'est configurée, cas fréquent avec un webmail ou sur mobile, et il peut
être bloqué depuis la page intégrée de Streamlit Cloud). On propose donc :
    1. le lien mailto (application de messagerie : Outlook, Mail, Thunderbird…) ;
    2. Gmail et Outlook.com dans le navigateur (aucune application nécessaire) ;
    3. le message prêt à copier-coller (fonctionne dans tous les cas).
Le message préparé est conservé dans st.session_state pour rester affiché.
"""
from __future__ import annotations

import html
import re
from urllib.parse import quote, urlencode

import streamlit as st

from views import ui

MODULES = ["RDM — Sections", "RDM — Poutres", "RDM — Flambement", "Béton armé — Cadres et étriers",
           "Note de calcul PDF", "Interface / affichage", "Autre"]
TYPES = ["Erreur de calcul", "Bug technique", "Suggestion d'amélioration", "Question"]


def preparer_message(nom: str, email: str, module: str, type_msg: str, description: str) -> tuple[str, str]:
    """Renvoie (sujet, corps) du message."""
    sujet = f"[{ui.APP_NOM}] {type_msg} — {module}"
    corps = (f"Bonjour,\n\nType : {type_msg}\nModule concerné : {module}\nNom : {nom}\nEmail : {email}\n\n"
             f"Description :\n{description}\n\n---\nMessage préparé depuis {ui.APP_NOM} v{ui.APP_VERSION}")
    return sujet, corps


def construire_mailto(sujet: str, corps: str) -> str:
    return f"mailto:{ui.CONTACT_EMAIL}?subject={quote(sujet)}&body={quote(corps)}"


def lien_gmail(sujet: str, corps: str) -> str:
    return "https://mail.google.com/mail/?" + urlencode(
        {"view": "cm", "fs": "1", "to": ui.CONTACT_EMAIL, "su": sujet, "body": corps}, quote_via=quote)


def lien_outlook(sujet: str, corps: str) -> str:
    return "https://outlook.live.com/mail/0/deeplink/compose?" + urlencode(
        {"to": ui.CONTACT_EMAIL, "subject": sujet, "body": corps}, quote_via=quote)


def _bouton_lien(texte: str, url: str, principal: bool = False) -> str:
    """Lien HTML stylé en bouton. target=_top : le lien mailto s'ouvre depuis la page
    principale et non depuis le cadre intégré (sinon certains navigateurs l'ignorent)."""
    cible = "_top" if url.startswith("mailto:") else "_blank"
    if principal:
        style = ("background:linear-gradient(135deg,#6366f1,#8b5cf6);color:#fff;border:0;"
                 "box-shadow:0 12px 24px -10px rgba(99,102,241,.7);")
    else:
        style = "background:#fff;color:#4338ca;border:1px solid #e0e7ff;box-shadow:0 4px 14px -8px rgba(67,56,202,.45);"
    return (f'<a href="{html.escape(url, quote=True)}" target="{cible}" rel="noopener noreferrer" '
            f'style="display:flex;align-items:center;justify-content:center;min-height:46px;padding:.5rem 1rem;'
            f'border-radius:14px;{style}font-weight:700;text-decoration:none;text-align:center;'
            f'margin-bottom:.5rem">{html.escape(texte)}</a>')


def _afficher_envoi(sujet: str, corps: str):
    st.success("Message prêt. Choisissez le moyen d'envoi qui vous convient.")
    c1, c2, c3 = st.columns(3)
    c1.markdown(_bouton_lien("Application de messagerie", construire_mailto(sujet, corps), True),
                unsafe_allow_html=True)
    c2.markdown(_bouton_lien("Envoyer avec Gmail", lien_gmail(sujet, corps)), unsafe_allow_html=True)
    c3.markdown(_bouton_lien("Envoyer avec Outlook.com", lien_outlook(sujet, corps)), unsafe_allow_html=True)
    st.caption("Si aucun bouton ne fonctionne, copiez le message ci-dessous (icône de copie en haut à droite "
               f"de chaque bloc) et envoyez-le à {ui.CONTACT_EMAIL}.")
    st.markdown("**Destinataire**")
    st.code(ui.CONTACT_EMAIL, language=None)
    st.markdown("**Objet**")
    st.code(sujet, language=None)
    st.markdown("**Message**")
    st.code(corps, language=None, wrap_lines=True)
    if st.button("Préparer un nouveau message", key="contact_reset"):
        st.session_state.pop("contact_message", None)
        st.rerun()


def page():
    ui.hero("Module 3 · Support", "Contact / Signaler un bug",
            "Signalez une erreur de calcul, un bug technique ou proposez une amélioration.",
            [(ui.CONTACT_EMAIL, "")])
    ui.section(1, "Formulaire de signalement",
               "Le formulaire prépare un email pré-rempli : application de messagerie, Gmail, Outlook.com "
               "ou copier-coller.", "sec-1", separateur=False)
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
                    st.session_state.pop("contact_message", None)
                    st.error("Merci de renseigner : " + ", ".join(erreurs) + ".")
                else:
                    st.session_state["contact_message"] = preparer_message(
                        nom.strip(), email.strip(), module, type_msg, description.strip())
            if st.session_state.get("contact_message"):
                _afficher_envoi(*st.session_state["contact_message"])
    with col_i:
        with st.container(border=True):
            ui.panneau_titre("Coordonnées")
            st.markdown("**Adresse de contact**")
            st.code(ui.CONTACT_EMAIL, language=None)
            st.markdown(_bouton_lien("Écrire directement", f"mailto:{ui.CONTACT_EMAIL}"), unsafe_allow_html=True)
        with st.container(border=True):
            ui.panneau_titre("Pour un signalement efficace")
            st.markdown("- valeurs saisies et module utilisé ;\n- résultat obtenu et résultat attendu ;\n"
                        "- référence réglementaire (article BAEL / EC2) ;\n"
                        "- si possible, la note de calcul PDF en pièce jointe.")
