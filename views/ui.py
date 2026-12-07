"""
views/ui.py
===========
Éléments d'interface communs : CSS responsive, en-têtes, cartes, pied de page,
compatibilité des paramètres de largeur selon la version de Streamlit.
"""
from __future__ import annotations

import streamlit as st

CONTACT_EMAIL = "mohamed-malek.kaddour@enis.tn"
APP_NOM = "RDM & BA Pro"
APP_VERSION = "1.0"


# -----------------------------------------------------------------------------
#  Largeur « pleine » compatible toutes versions de Streamlit
#  (use_container_width=True est remplacé par width="stretch" depuis 1.50)
# -----------------------------------------------------------------------------
def _version_tuple(v: str) -> tuple:
    out = []
    for p in v.split(".")[:2]:
        num = "".join(ch for ch in p if ch.isdigit())
        out.append(int(num) if num else 0)
    return tuple(out)


if _version_tuple(st.__version__) >= (1, 50):
    PLEINE_LARGEUR = {"width": "stretch"}
else:  # anciennes versions
    PLEINE_LARGEUR = {"use_container_width": True}


def graphique(fig, key: str | None = None):
    """Affiche une figure Plotly responsive (largeur du conteneur)."""
    st.plotly_chart(fig, config={"displaylogo": False, "responsive": True,
                                 "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
                    key=key, **PLEINE_LARGEUR)


# -----------------------------------------------------------------------------
#  CSS personnalisé
# -----------------------------------------------------------------------------
CSS = """
<style>
:root {
    --bleu: #0f4c81;
    --bleu-clair: #e8f1fa;
    --accent: #f47230;
    --texte: #1e293b;
    --gris: #64748b;
    --bord: #e2e8f0;
}
/* Conteneur principal : marges réduites, lecture confortable */
.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1400px; }

/* Bandeau titre */
.hero {
    background: linear-gradient(120deg, #0f4c81 0%, #1d6fb8 60%, #2b8fd6 100%);
    color: #fff; border-radius: 16px; padding: 1.4rem 1.6rem; margin-bottom: 1.2rem;
    box-shadow: 0 6px 24px rgba(15, 76, 129, .18);
}
.hero h1 { color: #fff !important; font-size: 1.75rem; margin: 0 0 .25rem 0; padding: 0; line-height: 1.25; }
.hero p  { color: #dbeafe; margin: 0; font-size: .98rem; }
.hero .badge {
    display: inline-block; background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.3);
    border-radius: 999px; padding: .15rem .7rem; font-size: .78rem; margin: .55rem .35rem 0 0;
}

/* Cartes de métriques */
div[data-testid="stMetric"] {
    background: #fff; border: 1px solid var(--bord); border-left: 4px solid var(--bleu);
    border-radius: 12px; padding: .8rem 1rem; box-shadow: 0 1px 3px rgba(15,23,42,.05);
}
[data-testid="stMetricLabel"] p { color: var(--gris); font-weight: 600; font-size: .85rem; }
/* libellés et valeurs longs : retour à la ligne plutôt que troncature « … » */
[data-testid="stMetric"] [data-testid="stMetricLabel"],
[data-testid="stMetric"] .stMarkdownEllipsis, [data-testid="stMetric"] .stMarkdownEllipsis p {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}
div[data-testid="stMetricValue"] { color: var(--texte); font-size: 1.45rem; }

/* Cartes génériques */
.carte {
    background: #fff; border: 1px solid var(--bord); border-radius: 14px; padding: 1.1rem 1.2rem;
    height: 100%; box-shadow: 0 1px 3px rgba(15,23,42,.05); transition: transform .15s, box-shadow .15s;
}
.carte:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(15,23,42,.08); }
.carte h3 { font-size: 1.08rem; margin: .2rem 0 .4rem 0; color: var(--bleu); }
.carte p, .carte li { color: #475569; font-size: .92rem; }
.carte .icone { font-size: 1.8rem; }

/* Bandeau de plan de répartition */
.plan { background: var(--bleu-clair); border-radius: 12px; padding: .9rem 1.1rem; border: 1px solid #c7dcf2; }
.plan b { color: var(--bleu); }

/* Titres de section */
.titre-section {
    font-size: 1.12rem; font-weight: 700; color: var(--bleu); margin: 1.1rem 0 .5rem 0;
    padding-bottom: .3rem; border-bottom: 2px solid var(--bleu-clair);
}

/* Boutons : grandes cibles tactiles (≥ 44 px) */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, .stLinkButton > a {
    min-height: 46px; border-radius: 10px; font-weight: 600;
}
/* Champs de saisie confortables au doigt */
.stNumberInput input, .stTextInput input, .stTextArea textarea, div[data-baseweb="select"] > div {
    min-height: 44px; font-size: 16px;   /* 16px évite le zoom automatique sur iOS */
}
/* Onglets défilables sur petit écran */
.stTabs [data-baseweb="tab-list"] { gap: .3rem; overflow-x: auto; flex-wrap: nowrap; }
.stTabs [data-baseweb="tab"] {
    background: #f1f5f9; border-radius: 10px 10px 0 0; padding: .55rem 1rem; white-space: nowrap;
}
.stTabs [aria-selected="true"] { background: var(--bleu-clair); color: var(--bleu); }

/* Barre latérale */
section[data-testid="stSidebar"] { background: #0f2d4a; }
section[data-testid="stSidebar"] * { color: #e2e8f0; }
section[data-testid="stSidebar"] .sidebar-contact {
    background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.15);
    border-radius: 12px; padding: .8rem; font-size: .85rem; word-break: break-all;
}
section[data-testid="stSidebar"] a { color: #93c5fd !important; }
section[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: .45rem .5rem; border-radius: 8px; min-height: 40px;
}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.08); }

/* Pied de page */
.pied {
    margin-top: 2.5rem; padding: 1.1rem; text-align: center; color: var(--gris); font-size: .85rem;
    border-top: 1px solid var(--bord);
}
.pied a { color: var(--bleu); font-weight: 600; text-decoration: none; word-break: break-all; }

/* Formules : défilement horizontal si trop longues (mobile) */
.katex-display { overflow-x: auto; overflow-y: hidden; padding: .2rem 0; }

/* ---------- Tablettes ---------- */
@media (max-width: 1024px) {
    .block-container { padding-left: 1.2rem; padding-right: 1.2rem; }
    .hero h1 { font-size: 1.5rem; }
}
/* ---------- Smartphones ---------- */
@media (max-width: 640px) {
    .block-container { padding: 1rem .7rem 2.5rem .7rem; }
    .hero { padding: 1rem 1.1rem; border-radius: 12px; }
    .hero h1 { font-size: 1.25rem; }
    .hero p { font-size: .88rem; }
    div[data-testid="stMetricValue"] { font-size: 1.2rem; }
    .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button { width: 100%; }
    .katex { font-size: .95em; }
}
</style>
"""


def injecter_css():
    st.markdown(CSS, unsafe_allow_html=True)


def bandeau(titre: str, sous_titre: str, badges: list[str] | None = None):
    b = "".join(f'<span class="badge">{x}</span>' for x in (badges or []))
    st.markdown(f'<div class="hero"><h1>{titre}</h1><p>{sous_titre}</p>{b}</div>', unsafe_allow_html=True)


def titre_section(texte: str):
    st.markdown(f'<div class="titre-section">{texte}</div>', unsafe_allow_html=True)


def carte(icone: str, titre: str, texte: str):
    st.markdown(f'<div class="carte"><div class="icone">{icone}</div><h3>{titre}</h3><p>{texte}</p></div>',
                unsafe_allow_html=True)


def afficher_etapes(etapes: list[str]):
    """Affiche des étapes de calcul : les lignes \\textbf deviennent des sous-titres."""
    for e in etapes:
        if e.startswith(r"\textbf"):
            st.markdown(f"**{_latex_inline(e)}**")
        else:
            st.latex(e)


def _latex_inline(e: str) -> str:
    """Transforme '\\textbf{abc } V(x) \\textbf{ def}' en texte markdown avec maths inline."""
    import re
    morceaux = re.split(r"\\textbf\{([^}]*)\}", e)
    out = ""
    for i, m in enumerate(morceaux):
        if i % 2 == 1:
            out += m
        elif m.strip():
            out += f" ${m.strip()}$ "
    return out.strip()


def fr(x: float, d: int = 2) -> str:
    """Format numérique français : espace fine pour les milliers, virgule décimale."""
    return f"{x:,.{d}f}".replace(",", "\u202f").replace(".", ",")


def verifications(verifs: list[tuple]):
    for lib, ok, det in verifs:
        if ok:
            st.success(f"**{lib}** — {det}", icon="✅")
        else:
            st.error(f"**{lib}** — {det}", icon="❌")


def barre_laterale(pages: list[str]) -> str:
    with st.sidebar:
        st.markdown(f"## 🏗️ {APP_NOM}")
        st.caption("Aide au calcul RDM & Béton armé — BAEL 91 rév. 99 / Eurocode 2")
        choix = st.radio("Navigation", pages, label_visibility="collapsed", key="navigation")
        st.divider()
        st.markdown(
            f'<div class="sidebar-contact">📬 <b>Contact & support</b><br>'
            f'<a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></div>',
            unsafe_allow_html=True)
        st.caption(f"Version {APP_VERSION}")
    return choix


def pied_de_page():
    st.markdown(
        f'<div class="pied">🏗️ <b>{APP_NOM}</b> — Outil d\'aide au calcul : les résultats doivent être '
        f'vérifiés par un ingénieur qualifié.<br>📧 Contact / signalement : '
        f'<a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></div>',
        unsafe_allow_html=True)


def bouton_pdf(pdf_bytes: bytes, nom_fichier: str, key: str):
    st.download_button("📄 Télécharger la note de calcul (PDF)", data=pdf_bytes, file_name=nom_fichier,
                       mime="application/pdf", key=key, type="primary", **PLEINE_LARGEUR)


def champs_projet(key: str) -> tuple[str, str]:
    """Champs facultatifs « projet / auteur » pour l'en-tête du PDF."""
    with st.expander("🧾 Informations pour la note de calcul (facultatif)"):
        c1, c2 = st.columns(2)
        projet = c1.text_input("Projet / ouvrage", key=f"{key}_projet", placeholder="Ex. : R+3 Sfax – Poutre P1")
        auteur = c2.text_input("Auteur", key=f"{key}_auteur", placeholder="Nom de l'ingénieur")
    return projet, auteur
