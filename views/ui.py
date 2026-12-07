"""
views/ui.py
===========
Composants d'interface communs, style « logiciel d'ingénierie » :
CSS responsive, en-tête, cartes de résultats, tableaux, barre latérale,
gestion de la note de calcul globale (st.session_state) et pied de page.
"""
from __future__ import annotations

import html
from datetime import datetime

import streamlit as st

from core.constructeurs import fr  # noqa: F401  (ré-exporté pour les vues)
from core.pdf_export import InfosProjet, generer_note_globale
from core.rapport import LIBELLES, ORDRE, ModuleRapport
from core.theme import ACCENT, BORDURE, FOND, PRIMAIRE, PRIMAIRE_CLAIR, TEXTE, TEXTE_2

CONTACT_EMAIL = "mohamed-malek.kaddour@enis.tn"
APP_NOM = "RDM & BA Pro"
APP_VERSION = "2.0"
NORMES = ["BAEL 91 rév. 99", "Eurocode 2", "RPA 99/2003", "Eurocode 8"]


# -----------------------------------------------------------------------------
#  Largeur pleine : use_container_width=True (anciennes versions) ou
#  width="stretch" (Streamlit ≥ 1.50, où use_container_width est déprécié).
# -----------------------------------------------------------------------------
def _version(v: str) -> tuple:
    return tuple(int("".join(c for c in p if c.isdigit()) or 0) for p in v.split(".")[:2])


PLEINE_LARGEUR = {"width": "stretch"} if _version(st.__version__) >= (1, 50) else {"use_container_width": True}


def graphique(fig, key: str | None = None):
    """Figure Plotly redimensionnable (largeur du conteneur)."""
    st.plotly_chart(fig, key=key, config={"displaylogo": False, "responsive": True,
                                          "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
                                          "toImageButtonOptions": {"format": "png", "scale": 2}},
                    **PLEINE_LARGEUR)


def tableau(df, hauteur: int | None = None):
    kw = {"hide_index": True, **PLEINE_LARGEUR}
    if hauteur:
        kw["height"] = hauteur
    st.dataframe(df, **kw)


# -----------------------------------------------------------------------------
#  CSS
# -----------------------------------------------------------------------------
CSS = f"""
<style>
:root {{
  --fond: {FOND}; --carte: #FFFFFF; --bord: {BORDURE}; --prim: {PRIMAIRE}; --prim-cl: {PRIMAIRE_CLAIR};
  --accent: {ACCENT}; --texte: {TEXTE}; --texte2: {TEXTE_2}; --ok: #1E7B4A; --ko: #B03A2E;
}}
html, body, [data-testid="stAppViewContainer"], .stApp {{
  background: var(--fond); color: var(--texte);
  font-family: "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}}
/* --- Masquer les éléments génériques de Streamlit --- */
#MainMenu, footer, [data-testid="stAppDeployButton"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"] {{ display: none !important; }}
header[data-testid="stHeader"] {{ background: transparent; height: 2.6rem; }}
.block-container {{ padding: 1.0rem 1.6rem 2.5rem 1.6rem; max-width: 1480px; }}
h1, h2, h3, h4 {{ color: var(--prim); letter-spacing: -.01em; }}

/* --- En-tête de l'application --- */
.entete {{
  display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .8rem;
  background: var(--prim); color: #fff; border-radius: 4px; padding: .85rem 1.2rem;
  border-bottom: 3px solid var(--accent); margin-bottom: .9rem;
}}
.entete .logo {{ display: flex; align-items: center; gap: .8rem; }}
.entete .logo svg {{ flex: 0 0 auto; }}
.entete .nom {{ font-size: 1.22rem; font-weight: 700; letter-spacing: .02em; line-height: 1.15; }}
.entete .sous {{ font-size: .80rem; color: #C9D6E8; letter-spacing: .04em; text-transform: uppercase; }}
.entete .normes {{ display: flex; flex-wrap: wrap; gap: .35rem; }}
.entete .norme {{
  font-size: .74rem; font-weight: 600; padding: .22rem .55rem; border: 1px solid rgba(255,255,255,.45);
  border-radius: 2px; color: #fff; background: rgba(255,255,255,.06); white-space: nowrap;
}}
/* --- Titre de module (fil d'Ariane) --- */
.titre-module {{
  background: #fff; border: 1px solid var(--bord); border-left: 4px solid var(--prim); border-radius: 4px;
  padding: .7rem 1rem; margin-bottom: .9rem;
}}
.titre-module .fil {{ font-size: .74rem; color: var(--texte2); text-transform: uppercase; letter-spacing: .06em; }}
.titre-module .t {{ font-size: 1.18rem; font-weight: 700; color: var(--prim); margin-top: .1rem; }}
.titre-module .d {{ font-size: .88rem; color: var(--texte2); margin-top: .15rem; }}

/* --- Panneaux (cartes) : conteneurs st.container(border=True) --- */
div[data-testid="stVerticalBlockBorderWrapper"] {{
  background: #fff; border: 1px solid var(--bord) !important; border-radius: 4px !important;
  box-shadow: 0 1px 2px rgba(17,24,39,.04);
}}
.panneau-titre {{
  font-size: .82rem; font-weight: 700; color: var(--prim); text-transform: uppercase; letter-spacing: .06em;
  border-bottom: 1px solid var(--bord); padding-bottom: .4rem; margin: .1rem 0 .7rem 0;
}}

/* --- Cartes de résultats (grille responsive) --- */
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .55rem; margin-bottom: .6rem; }}
.kpi {{
  background: #fff; border: 1px solid var(--bord); border-top: 3px solid var(--prim); border-radius: 3px;
  padding: .55rem .75rem .6rem .75rem; min-width: 0;
}}
.kpi.critique {{ border-top-color: var(--accent); background: #FFF8F1; }}
.kpi.ok {{ border-top-color: var(--ok); }}
.kpi.ko {{ border-top-color: var(--ko); background: #FDF3F2; }}
.kpi .l {{ font-size: .8rem; color: var(--texte2); font-weight: 600; line-height: 1.25; }}
.kpi .v {{ font-size: 1.28rem; font-weight: 700; color: var(--texte); margin-top: .15rem; font-variant-numeric: tabular-nums; }}
.kpi .u {{ font-size: .85rem; font-weight: 500; color: var(--texte2); margin-left: .15rem; }}
.kpi .e {{ font-size: .74rem; font-weight: 700; margin-top: .2rem; }}
.kpi.ok .e {{ color: var(--ok); }} .kpi.ko .e {{ color: var(--ko); }} .kpi.critique .e {{ color: #A85A12; }}

/* --- Bandeau de plan de répartition / informations --- */
.encadre {{ background: var(--prim-cl); border: 1px solid #C7D3E3; border-radius: 3px; padding: .75rem 1rem;
           font-size: .93rem; line-height: 1.55; }}
.encadre b {{ color: var(--prim); }}
.encadre .crit {{ color: #A85A12; font-weight: 700; }}

/* --- Statuts de vérification --- */
.verif {{ display: flex; gap: .6rem; align-items: flex-start; padding: .45rem .6rem; border-bottom: 1px solid var(--bord);
         font-size: .9rem; }}
.verif:last-child {{ border-bottom: none; }}
.verif .s {{ flex: 0 0 auto; font-size: .72rem; font-weight: 700; padding: .12rem .45rem; border-radius: 2px; color: #fff; }}
.verif .s.ok {{ background: var(--ok); }} .verif .s.ko {{ background: var(--ko); }}
.verif .d {{ color: var(--texte2); }}

/* --- Onglets --- */
.stTabs [data-baseweb="tab-list"] {{ gap: 0; border-bottom: 2px solid var(--bord); overflow-x: auto; flex-wrap: nowrap; }}
.stTabs [data-baseweb="tab"] {{
  padding: .6rem 1.1rem; font-weight: 600; color: var(--texte2); white-space: nowrap; border-radius: 0;
}}
.stTabs [aria-selected="true"] {{ color: var(--prim); }}
.stTabs [data-baseweb="tab-highlight"] {{ background: var(--accent); height: 3px; }}

/* --- Contrôles : cibles tactiles ≥ 44 px, 16 px (pas de zoom iOS) --- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, .stLinkButton > a {{
  min-height: 46px; border-radius: 3px; font-weight: 600; letter-spacing: .01em;
}}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"], .stLinkButton > a[kind="primary"] {{
  background: var(--prim); border-color: var(--prim);
}}
.stNumberInput input, .stTextInput input, .stTextArea textarea, div[data-baseweb="select"] > div {{
  min-height: 44px; font-size: 16px; border-radius: 3px;
}}
label[data-testid="stWidgetLabel"] p {{ font-weight: 600; color: var(--texte); font-size: .86rem; }}
[data-testid="stExpander"] details {{ border-radius: 3px; border-color: var(--bord); background: #fff; }}
.katex-display {{ overflow-x: auto; overflow-y: hidden; padding: .15rem 0; margin: .35rem 0; }}

/* --- Barre latérale --- */
section[data-testid="stSidebar"] {{ background: #13284A; border-right: 1px solid #0C1B33; }}
section[data-testid="stSidebar"] * {{ color: #E5EBF3; }}
section[data-testid="stSidebar"] .sb-titre {{
  font-size: .72rem; text-transform: uppercase; letter-spacing: .09em; color: #93A7C3 !important;
  margin: 1rem 0 .35rem 0; font-weight: 700;
}}
section[data-testid="stSidebar"] [role="radiogroup"] label {{
  padding: .5rem .55rem; border-radius: 3px; min-height: 42px; width: 100%;
}}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(255,255,255,.07); }}
section[data-testid="stSidebar"] input, section[data-testid="stSidebar"] textarea,
section[data-testid="stSidebar"] div[data-baseweb="select"] * {{ color: {TEXTE} !important; }}
section[data-testid="stSidebar"] .stButton > button, section[data-testid="stSidebar"] .stDownloadButton > button {{
  background: {ACCENT}; border: 1px solid {ACCENT}; color: #fff; width: 100%;
}}
section[data-testid="stSidebar"] .stButton > button p, section[data-testid="stSidebar"] .stDownloadButton > button p {{
  color: #fff !important;
}}
section[data-testid="stSidebar"] [data-testid="stExpander"] details {{ background: rgba(255,255,255,.04);
  border-color: rgba(255,255,255,.18); }}
.sb-contact {{ border: 1px solid rgba(255,255,255,.2); border-radius: 3px; padding: .65rem .75rem;
              font-size: .84rem; }}
.sb-contact a {{ color: #F5B57A !important; font-weight: 600; text-decoration: none; word-break: break-all; }}
.sb-module {{ font-size: .82rem; line-height: 1.35; }}

/* --- Pied de page --- */
.pied {{ margin-top: 2rem; padding: .9rem 0 .2rem 0; border-top: 1px solid var(--bord); color: var(--texte2);
        font-size: .82rem; display: flex; flex-wrap: wrap; justify-content: space-between; gap: .4rem; }}
.pied a {{ color: var(--prim); font-weight: 700; text-decoration: none; word-break: break-all; }}

/* --- Tablettes --- */
@media (max-width: 1024px) {{
  .block-container {{ padding: .8rem 1rem 2rem 1rem; }}
  .entete .normes {{ width: 100%; }}
}}
/* --- Smartphones --- */
@media (max-width: 640px) {{
  .block-container {{ padding: .6rem .55rem 2rem .55rem; }}
  .entete {{ padding: .7rem .8rem; }}
  .entete .nom {{ font-size: 1.05rem; }}
  .kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .kpi .v {{ font-size: 1.08rem; }}
  .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, .stLinkButton > a {{ width: 100%; }}
  .pied {{ flex-direction: column; }}
}}
</style>
"""

LOGO = """<svg width="38" height="38" viewBox="0 0 38 38" aria-hidden="true">
<rect x="1" y="1" width="36" height="36" rx="3" fill="none" stroke="#E67E22" stroke-width="2"/>
<rect x="6" y="11" width="26" height="5" fill="#FFFFFF"/>
<path d="M8 16 L8 30 M30 16 L30 30" stroke="#FFFFFF" stroke-width="2.4"/>
<path d="M10 22 Q19 30 28 22" fill="none" stroke="#E67E22" stroke-width="2"/>
<path d="M5 31 L33 31" stroke="#C9D6E8" stroke-width="1.5"/></svg>"""


def injecter_css():
    st.markdown(CSS, unsafe_allow_html=True)


def entete():
    normes = "".join(f'<span class="norme">{n}</span>' for n in NORMES)
    st.markdown(
        f'<div class="entete"><div class="logo">{LOGO}<div><div class="nom">{APP_NOM}</div>'
        f'<div class="sous">Calcul de structures — RDM &amp; Béton armé</div></div></div>'
        f'<div class="normes">{normes}</div></div>', unsafe_allow_html=True)


def titre_module(fil: str, titre: str, description: str = ""):
    d = f'<div class="d">{description}</div>' if description else ""
    st.markdown(f'<div class="titre-module"><div class="fil">{fil}</div><div class="t">{titre}</div>{d}</div>',
                unsafe_allow_html=True)


def panneau_titre(texte: str):
    st.markdown(f'<div class="panneau-titre">{texte}</div>', unsafe_allow_html=True)


def kpis(cartes: list[tuple]):
    """Cartes de résultats. Chaque carte : (libellé, valeur, unité[, état[, commentaire]]).
    état ∈ {None, 'ok', 'ko', 'critique'}."""
    blocs = []
    for c in cartes:
        lib, val, unite = c[0], c[1], c[2]
        etat = c[3] if len(c) > 3 else None
        com = c[4] if len(c) > 4 else ""
        e = f'<div class="e">{html.escape(com)}</div>' if com else ""
        blocs.append(f'<div class="kpi {etat or ""}"><div class="l">{html.escape(lib)}</div>'
                     f'<div class="v">{html.escape(str(val))}<span class="u">{html.escape(unite)}</span></div>{e}</div>')
    st.markdown(f'<div class="kpis">{"".join(blocs)}</div>', unsafe_allow_html=True)


def verifications(verifs: list[tuple]):
    lignes = "".join(
        f'<div class="verif"><span class="s {"ok" if ok else "ko"}">{"CONFORME" if ok else "NON CONFORME"}</span>'
        f'<div><b>{html.escape(lib)}</b><br><span class="d">{html.escape(det)}</span></div></div>'
        for lib, ok, det in verifs)
    st.markdown(f'<div>{lignes}</div>', unsafe_allow_html=True)


def afficher_etapes(etapes: list[str]):
    """Étapes de calcul : les lignes \\textbf deviennent des sous-titres."""
    import re
    for e in etapes:
        if e.startswith(r"\textbf"):
            morceaux = re.split(r"\\textbf\{([^}]*)\}", e)
            txt = "".join(m if i % 2 else (f" ${m.strip()}$ " if m.strip() else "") for i, m in enumerate(morceaux))
            st.markdown(f"**{txt.strip()}**")
        else:
            st.latex(e)


# -----------------------------------------------------------------------------
#  Note de calcul globale (st.session_state)
# -----------------------------------------------------------------------------
def _rapport() -> dict:
    return st.session_state.setdefault("rapport_modules", {})


def enregistrer(module: ModuleRapport):
    """Mémorise (ou met à jour) automatiquement le chapitre d'un module."""
    _rapport()[module.cle] = module


def _modules_inclus() -> list[ModuleRapport]:
    rap = _rapport()
    return [rap[k] for k in ORDRE if k in rap and st.session_state.get(f"inclure_{k}", True)]


def _infos_projet() -> InfosProjet:
    g = st.session_state.get
    return InfosProjet(projet=g("pj_projet", ""), element=g("pj_element", ""), maitre_ouvrage=g("pj_mo", ""),
                       auteur=g("pj_auteur", ""), reference=g("pj_ref", ""), indice=g("pj_indice", "A"))


def bouton_note_globale(cle: str):
    """Bouton unique « Générer la Note de Calcul Globale (PDF) » + téléchargement."""
    modules = _modules_inclus()
    if st.button("Générer la Note de Calcul Globale (PDF)", key=f"gen_{cle}", type="primary",
                 disabled=not modules, **PLEINE_LARGEUR):
        with st.spinner("Assemblage de la note de calcul…"):
            st.session_state["pdf_global"] = generer_note_globale(modules, _infos_projet())
            st.session_state["pdf_global_info"] = (datetime.now(), [m.cle for m in modules])
    if not modules:
        st.caption("Effectuez au moins un calcul pour alimenter la note.")
    if st.session_state.get("pdf_global"):
        quand, cles = st.session_state["pdf_global_info"]
        nom = (st.session_state.get("pj_ref") or "note_de_calcul").replace(" ", "_")
        st.download_button(f"Télécharger le PDF ({len(cles)} module{'s' if len(cles) > 1 else ''})",
                           data=st.session_state["pdf_global"], file_name=f"{nom}_{quand:%Y%m%d_%H%M}.pdf",
                           mime="application/pdf", key=f"dl_{cle}", **PLEINE_LARGEUR)
        st.caption(f"Note générée à {quand:%H:%M:%S}. Regénérez-la après toute modification.")


# -----------------------------------------------------------------------------
#  Barre latérale, pied de page
# -----------------------------------------------------------------------------
def barre_laterale(pages: list[str]):
    """Construit la barre latérale ; renvoie (page choisie, zone réservée à la note globale)."""
    with st.sidebar:
        st.markdown(f"<div style='display:flex;gap:.6rem;align-items:center;margin-top:.2rem'>{LOGO}"
                    f"<div><div style='font-weight:700;font-size:1.05rem'>{APP_NOM}</div>"
                    f"<div style='font-size:.72rem;color:#93A7C3'>Version {APP_VERSION}</div></div></div>",
                    unsafe_allow_html=True)
        st.markdown('<div class="sb-titre">Modules</div>', unsafe_allow_html=True)
        choix = st.radio("Navigation", pages, label_visibility="collapsed", key="navigation")

        # Zone remplie APRÈS l'exécution de la page (voir completer_barre_laterale),
        # pour que les modules calculés dans ce même passage y figurent déjà.
        zone_note = st.container()
        st.markdown('<div class="sb-titre">Contact & support</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="sb-contact">Signaler un bug ou une erreur de calcul :<br>'
                    f'<a href="mailto:{CONTACT_EMAIL}" target="_top">{CONTACT_EMAIL}</a></div>', unsafe_allow_html=True)
    return choix, zone_note


def completer_barre_laterale(zone):
    """Identification du projet, modules mémorisés et bouton de la note globale (barre latérale)."""
    with zone:
        st.markdown('<div class="sb-titre">Note de calcul globale</div>', unsafe_allow_html=True)
        st.session_state.setdefault("pj_indice", "A")
        with st.expander("Identification du projet", expanded=False):
            st.text_input("Projet / ouvrage", key="pj_projet", placeholder="Ex. : Immeuble R+3 — Sfax")
            st.text_input("Élément étudié", key="pj_element", placeholder="Ex. : Poutre P1, niveau +3,06")
            st.text_input("Maître d'ouvrage", key="pj_mo")
            st.text_input("Auteur / ingénieur", key="pj_auteur")
            c1, c2 = st.columns([2, 1])
            c1.text_input("Référence", key="pj_ref", placeholder="NC-001")
            c2.text_input("Indice", key="pj_indice")
        rap = _rapport()
        if rap:
            st.caption("Modules mémorisés (cochez pour inclure) :")
            for k in ORDRE:
                if k in rap:
                    st.session_state.setdefault(f"inclure_{k}", True)
                    st.checkbox(LIBELLES[k], key=f"inclure_{k}", help=rap[k].resume)
        else:
            st.caption("Aucun calcul pour l'instant : les résultats de chaque module sont mémorisés "
                       "automatiquement dès qu'ils sont calculés.")
        bouton_note_globale("sidebar")


def bas_de_page():
    """Bloc « note globale » en bas de chaque page de calcul + pied de page."""
    with st.container(border=True):
        c1, c2 = st.columns([1.6, 1], gap="large", vertical_alignment="center")
        with c1:
            panneau_titre("Note de calcul globale")
            n = len(_modules_inclus())
            st.markdown(f"Les hypothèses, formules, tableaux et schémas de **{n} module{'s' if n > 1 else ''}** "
                        "calculé(s) seront regroupés dans un **PDF unique** (page de garde, sommaire, "
                        "chapitres, pagination). Identification du projet : menu latéral.")
        with c2:
            bouton_note_globale("bas")


def pied_de_page():
    st.markdown(
        f'<div class="pied"><span><b>{APP_NOM}</b> v{APP_VERSION} — Outil d\'aide au calcul ; les résultats '
        f'doivent être vérifiés par un ingénieur qualifié.</span>'
        f'<span>Contact / signalement : <a href="mailto:{CONTACT_EMAIL}" target="_top">{CONTACT_EMAIL}</a></span></div>',
        unsafe_allow_html=True)
