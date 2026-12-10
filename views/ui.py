"""
views/ui.py
===========
Composants d'interface communs — style « studio » (indigo / violet) :
police Inter, fond dégradé clair, barre de navigation supérieure (pas de menu
latéral), bandeau d'accueil (hero), sections numérotées, cartes arrondies,
métriques en dégradé, boutons en dégradé ; entièrement responsive.

Contient aussi la gestion de la note de calcul globale (st.session_state).
"""
from __future__ import annotations

import html
import re
from datetime import datetime

import streamlit as st

from core.constructeurs import fr  # noqa: F401  (ré-exporté pour les vues)
from core.pdf_export import InfosProjet, generer_note_globale
from core.rapport import LIBELLES, ORDRE, ModuleRapport

CONTACT_EMAIL = "mohamed-malek.kaddour@enis.tn"
APP_NOM = "RDM & BA Pro"
APP_VERSION = "2.1"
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
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp, button, input, textarea, select { font-family: 'Inter', 'Segoe UI', Roboto, sans-serif; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea,
.stApp button p, .stApp [data-baseweb="select"], .stApp [data-baseweb="tab"], .stApp .stCaption,
.sec-title, .brand, .kpi, .hero, .verif, .hint, .encadre, .footer { font-family: 'Inter', 'Segoe UI', Roboto, sans-serif !important; }
.stApp { background: linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%); background-attachment: fixed; color: #0f172a; }
html { scroll-behavior: smooth; }

/* --- Pas de menu latéral ni d'en-tête Streamlit (navigation en haut de page) --- */
[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"], header[data-testid="stHeader"], #MainMenu, footer,
[data-testid="stAppDeployButton"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }
.block-container { max-width: 1180px; padding: 1.2rem 1.5rem 4rem 1.5rem; }

/* --- Barre de navigation --- */
.brand { font-weight: 800; font-size: 20px; color: #1e1b4b; display: flex; align-items: center; gap: 10px;
         padding: 4px 0; line-height: 1.1; }
.brand span { background: linear-gradient(135deg,#6366f1,#8b5cf6); -webkit-background-clip: text; background-clip: text;
              -webkit-text-fill-color: transparent; }
.brand small { display: block; font-size: 11.5px; font-weight: 600; color: #64748b; -webkit-text-fill-color: #64748b;
               letter-spacing: .02em; margin-top: 2px; }
.brand .logo { width: 38px; height: 38px; border-radius: 12px; flex-shrink: 0; display: flex; align-items: center;
               justify-content: center; background: linear-gradient(135deg,#6366f1,#8b5cf6);
               box-shadow: 0 8px 18px -8px rgba(99,102,241,.8); }
/* boutons de navigation (st.segmented_control) en pastilles */
div[data-testid="stButtonGroup"] { width: 100%; }
div[data-testid="stButtonGroup"] > div { flex-wrap: wrap; gap: 8px; justify-content: flex-end; }
div[data-testid="stButtonGroup"] button {
  background: #fff !important; border: 1px solid #e0e7ff !important; border-radius: 12px !important;
  padding: 8px 14px !important; min-height: 44px; box-shadow: 0 4px 14px -8px rgba(67,56,202,.45);
  color: #1e1b4b !important; font-weight: 600 !important; }
div[data-testid="stButtonGroup"] button:hover { background: #eef2ff !important; }
div[data-testid="stButtonGroup"] button[kind="segmented_controlActive"],
div[data-testid="stButtonGroup"] button[aria-checked="true"], div[data-testid="stButtonGroup"] button[aria-pressed="true"] {
  background: linear-gradient(135deg,#6366f1,#8b5cf6) !important; color: #fff !important; border-color: transparent !important; }
div[data-testid="stButtonGroup"] button[kind="segmented_controlActive"] *,
div[data-testid="stButtonGroup"] button[aria-checked="true"] *, div[data-testid="stButtonGroup"] button[aria-pressed="true"] * {
  color: #fff !important; }
.contact-mini { text-align: right; font-size: 12.5px; color: #64748b; margin-top: -4px; }
.contact-mini a { color: #4338ca; font-weight: 700; text-decoration: none; word-break: break-all; }

/* --- Bandeau d'accueil (hero) --- */
.hero { background: radial-gradient(circle at 15% 20%, #6366f1 0%, #4338ca 35%, #0f172a 100%);
  border-radius: 28px; padding: 48px 52px; color: #fff; margin: 14px 0 30px 0;
  box-shadow: 0 25px 60px -20px rgba(67,56,202,.55); position: relative; overflow: hidden; }
.hero::after { content: ""; position: absolute; right: -80px; top: -80px; width: 340px; height: 340px;
  border-radius: 50%; background: rgba(255,255,255,.07); pointer-events: none; }
.hero .tag { display: inline-block; padding: 6px 14px; border-radius: 999px; font-size: 12.5px; font-weight: 600;
  background: rgba(255,255,255,.14); letter-spacing: .05em; margin-bottom: 16px; text-transform: uppercase; }
.stApp .hero h1, .hero h1 { font-size: 46px; font-weight: 800; margin: 0 0 12px 0; padding: 0; line-height: 1.07; color: #fff !important;
  font-family: 'Inter', sans-serif; letter-spacing: -.02em; }
.hero p { font-size: 17.5px; opacity: .88; max-width: 760px; margin: 0; line-height: 1.6; }
.hero .chips { margin-top: 24px; display: flex; flex-wrap: wrap; gap: 10px; position: relative; z-index: 1; }
.hero .chips a, .hero .chips span { background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.22);
  padding: 8px 14px; border-radius: 12px; font-size: 14px; font-weight: 500; color: #fff !important;
  text-decoration: none !important; transition: background .2s, transform .2s; display: inline-flex; align-items: center; gap: 7px; }
.hero .chips a:hover { background: rgba(255,255,255,.28); transform: translateY(-2px); }
.hero .chips b { display: inline-flex; width: 20px; height: 20px; border-radius: 50%; border: 1.5px solid #fff;
  align-items: center; justify-content: center; font-size: 11.5px; font-weight: 700; }

/* --- Sections numérotées --- */
.sec-anchor { scroll-margin-top: 24px; display: block; height: 0; }
.sec-head { display: flex; align-items: center; gap: 18px; margin: 46px 0 6px 0; }
.sec-num { width: 54px; height: 54px; border-radius: 16px; display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 22px; color: #fff; flex-shrink: 0; background: linear-gradient(135deg, #6366f1, #8b5cf6);
  box-shadow: 0 10px 22px -8px rgba(99,102,241,.7); }
.stApp .sec-title, .sec-title { font-size: 30px !important; padding: 0 !important; font-weight: 800; color: #0f172a; margin: 0; line-height: 1.15; letter-spacing: -.01em; }
.sec-sub { color: #64748b; font-size: 16px; margin: 0 0 20px 72px; line-height: 1.55; }
.divider { height: 1px; background: linear-gradient(90deg, transparent, #c7d2fe, transparent); margin: 44px 0 0 0; }

/* --- Cartes --- */
div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stLayoutWrapper"] > div[data-testid="stVerticalBlock"][data-test-scroll-behavior] { background: #fff; border-radius: 20px !important;
  border: 1px solid #e2e8f0 !important; box-shadow: 0 8px 28px -14px rgba(15,23,42,.18); }
.card-title { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #6366f1;
  margin: 2px 0 10px 0; }
.hint { font-size: 13.5px; color: #475569; background: #f8fafc; border: 1px dashed #c7d2fe; border-radius: 12px;
  padding: 10px 14px; margin: 4px 0 12px 0; line-height: 1.55; }
.hint b { color: #4338ca; }
.hint .crit { color: #e11d48; font-weight: 700; }
.encadre { font-size: 14.5px; color: #1e1b4b; background: linear-gradient(135deg,#f8fafc,#eef2ff); border: 1px solid #e0e7ff;
  border-left: 4px solid #6366f1; border-radius: 14px; padding: 12px 16px; line-height: 1.7; }
.encadre .crit { color: #e11d48; font-weight: 700; }

/* --- Cartes de résultats (style st.metric) --- */
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 4px 0 12px 0; }
.kpi { background: linear-gradient(135deg, #f8fafc, #eef2ff); border: 1px solid #e0e7ff; padding: 14px 18px;
  border-radius: 16px; min-width: 0; }
.kpi.critique { background: linear-gradient(135deg, #fff1f2, #ffe4e6); border-color: #fecdd3; }
.kpi.ok { background: linear-gradient(135deg, #f0fdf4, #dcfce7); border-color: #bbf7d0; }
.kpi.ko { background: linear-gradient(135deg, #fff1f2, #ffe4e6); border-color: #fda4af; }
.kpi .l { font-size: 13px; color: #64748b; font-weight: 600; line-height: 1.3; }
.kpi .v { font-size: 22px; font-weight: 700; color: #1e1b4b; margin-top: 4px; font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere; }
.kpi .u { font-size: 14px; font-weight: 600; color: #475569; margin-left: 3px; }
.kpi .e { font-size: 12.5px; font-weight: 700; margin-top: 4px; color: #4338ca; }
.kpi.ok .e { color: #047857; } .kpi.ko .e, .kpi.critique .e { color: #be123c; }
div[data-testid="stMetric"] { background: linear-gradient(135deg, #f8fafc, #eef2ff); border: 1px solid #e0e7ff;
  padding: 14px 18px; border-radius: 16px; }

/* --- Vérifications --- */
.verif { display: flex; gap: 12px; align-items: flex-start; padding: 12px 14px; border: 1px solid #e2e8f0;
  border-radius: 14px; margin-bottom: 8px; background: #fff; font-size: 14.5px; }
.verif .s { flex: 0 0 auto; font-size: 11.5px; font-weight: 700; padding: 4px 10px; border-radius: 999px; color: #fff; }
.verif .s.ok { background: linear-gradient(135deg,#10b981,#059669); } .verif .s.ko { background: linear-gradient(135deg,#fb7185,#e11d48); }
.verif .d { color: #64748b; }

/* --- Onglets --- */
.stTabs [data-baseweb="tab-list"] { gap: 6px; overflow-x: auto; flex-wrap: nowrap; }
.stTabs [data-baseweb="tab"] { white-space: nowrap; font-weight: 600; color: #475569; }
.stTabs [aria-selected="true"] { color: #4338ca; }
.stTabs [data-baseweb="tab-highlight"] { background: linear-gradient(90deg,#6366f1,#8b5cf6); }

/* --- Champs et boutons : arrondis, cibles tactiles ≥ 44 px, 16 px (pas de zoom iOS) --- */
.stNumberInput input, .stTextInput input, .stTextArea textarea { font-size: 16px; }
.stNumberInput > div > div, .stTextInput > div > div, .stTextArea > div > div,
.stSelectbox div[data-baseweb="select"] > div { border-radius: 12px !important; min-height: 44px; }
label[data-testid="stWidgetLabel"] p { font-weight: 500; color: #334155; }
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, .stLinkButton > a {
  min-height: 46px; border-radius: 14px !important; font-weight: 700 !important; }
.stDownloadButton button, .stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"],
.stLinkButton a[kind="primary"] {
  background: linear-gradient(135deg, #6366f1, #8b5cf6) !important; color: #fff !important; border: 0 !important;
  padding: 12px 26px !important; box-shadow: 0 12px 24px -10px rgba(99,102,241,.7); transition: transform .15s; }
.stDownloadButton button *, .stButton button[kind="primary"] *, .stFormSubmitButton button[kind="primary"] * { color: #fff !important; }
.stDownloadButton button:hover, .stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primary"]:hover { transform: translateY(-2px); }
.stButton button[kind="secondary"] { border: 1px solid #e0e7ff; background: #fff; color: #1e1b4b; }
[data-testid="stExpander"] details { border-radius: 14px; border-color: #e2e8f0; background: #fff; }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
.katex-display { overflow-x: auto; overflow-y: hidden; padding: .15rem 0; }

/* --- Cartes d'accueil --- */
.mod-card { height: 100%; }
.mod-card .n { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #6366f1; }
.mod-card h3 { font-size: 19px; font-weight: 800; color: #0f172a; margin: 6px 0 8px 0; padding: 0; }
.mod-card p { color: #64748b; font-size: 14.5px; line-height: 1.6; margin: 0; }

/* --- Contact & pied de page --- */
.contact-card a { color: #4338ca; font-weight: 700; text-decoration: none; word-break: break-all; }
.footer { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 60px; line-height: 1.7; }
.footer a { color: #4338ca; font-weight: 700; text-decoration: none; word-break: break-all; }

/* --- Tablettes --- */
@media (max-width: 1024px) {
  .block-container { padding: 1rem 1.1rem 3rem 1.1rem; }
  .hero { padding: 36px 34px; border-radius: 24px; }
  .stApp .hero h1, .hero h1 { font-size: 38px !important; }
  div[data-testid="stButtonGroup"] > div { justify-content: flex-start; }
  .contact-mini { text-align: left; }
}
/* --- Smartphones --- */
@media (max-width: 640px) {
  .block-container { padding: .7rem .7rem 2.5rem .7rem; }
  .brand { font-size: 18px; }
  .hero { padding: 24px 20px; border-radius: 20px; margin: 8px 0 18px 0; }
  .hero::after { width: 200px; height: 200px; right: -70px; top: -70px; }
  .stApp .hero h1, .hero h1 { font-size: 28px !important; }
  .hero p { font-size: 15px; }
  .hero .chips a, .hero .chips span { font-size: 13px; padding: 7px 11px; }
  .sec-head { gap: 12px; margin-top: 30px; }
  .sec-num { width: 42px; height: 42px; border-radius: 13px; font-size: 18px; }
  .stApp .sec-title, .sec-title { font-size: 22px !important; }
  .sec-sub { margin-left: 0; font-size: 14.5px; }
  .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .kpi { padding: 11px 12px; border-radius: 14px; }
  .kpi .v { font-size: 18px; }
  div[data-testid="stVerticalBlockBorderWrapper"],
  div[data-testid="stLayoutWrapper"] > div[data-testid="stVerticalBlock"][data-test-scroll-behavior] { border-radius: 16px !important; }
  div[data-testid="stButtonGroup"] button { flex: 1 1 auto; }
  .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, .stLinkButton > a { width: 100%; }
}
</style>
"""

LOGO = ("<svg width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='#fff' stroke-width='2.2' "
        "stroke-linecap='round' aria-hidden='true'><path d='M3 7h18'/><path d='M5 7v12M19 7v12'/>"
        "<path d='M7 12q5 5 10 0'/><path d='M2 20h20'/></svg>")


def injecter_css():
    st.markdown(CSS, unsafe_allow_html=True)


# -----------------------------------------------------------------------------
#  Navigation, hero, sections
# -----------------------------------------------------------------------------
def barre_navigation(pages: list[str]) -> str:
    """Marque à gauche, pastilles de navigation à droite (s'empilent sur mobile)."""
    st.session_state.setdefault("navigation", pages[0])
    c1, c2 = st.columns([1, 1.9], vertical_alignment="center")
    with c1:
        st.markdown(f"<div class='brand'><div class='logo'>{LOGO}</div><div><span>{APP_NOM}</span>"
                    f"<small>Calcul de structures · RDM &amp; Béton armé</small></div></div>", unsafe_allow_html=True)
    with c2:
        choix = st.segmented_control("Navigation", pages, key="navigation", label_visibility="collapsed")
        st.markdown(f"<div class='contact-mini'>Support : <a href='mailto:{CONTACT_EMAIL}' target='_top'>"
                    f"{CONTACT_EMAIL}</a></div>", unsafe_allow_html=True)
    if choix is None:                       # un second clic désélectionne : on reste sur la page
        choix = st.session_state.get("_derniere_page", pages[0])
    st.session_state["_derniere_page"] = choix
    return choix


def hero(tag: str, titre: str, texte: str, chips: list[tuple[str, str]] | None = None):
    """Bandeau d'en-tête de page. chips : [(libellé, ancre)] ; ancre vide = simple étiquette."""
    liens = ""
    for i, (lib, ancre) in enumerate(chips or [], 1):
        if ancre:
            liens += f"<a href='#{ancre}'><b>{i}</b>{html.escape(lib)}</a>"
        else:
            liens += f"<span>{html.escape(lib)}</span>"
    bloc = f"<div class='chips'>{liens}</div>" if liens else ""
    st.markdown(f"<div class='hero'><div class='tag'>{tag}</div><h1>{titre}</h1><p>{texte}</p>{bloc}</div>",
                unsafe_allow_html=True)


def section(num, titre: str, sous_titre: str = "", ancre: str = "", separateur: bool = True):
    """En-tête de section numérotée (pastille dégradée + grand titre + sous-titre)."""
    sep = "<div class='divider'></div>" if separateur else ""
    a = f"<span class='sec-anchor' id='{ancre}'></span>" if ancre else ""
    sub = f"<p class='sec-sub'>{sous_titre}</p>" if sous_titre else ""
    st.markdown(f"{sep}{a}<div class='sec-head'><div class='sec-num'>{num}</div>"
                f"<h2 class='sec-title'>{titre}</h2></div>{sub}", unsafe_allow_html=True)


def panneau_titre(texte: str):
    st.markdown(f"<div class='card-title'>{texte}</div>", unsafe_allow_html=True)


def astuce(texte_html: str):
    st.markdown(f"<div class='hint'>{texte_html}</div>", unsafe_allow_html=True)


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
CLES_PROJET = ["pj_projet", "pj_element", "pj_mo", "pj_auteur", "pj_ref", "pj_indice"]
PREFIXES_SAISIE = ("s_", "p_", "f_", "ba_")          # données des modules de calcul
NON_CONSERVES = {"s_use", "p_q", "p_p"}               # boutons et tableaux éditables (non réaffectables)


def conserver_saisies():
    """Streamlit efface l'état d'un widget absent de la page affichée : on le réaffecte
    à chaque passage pour conserver l'identification du projet et les choix d'inclusion
    lorsque l'on change de page."""
    for k in list(st.session_state.keys()):
        if (k in CLES_PROJET or k.startswith("inclure_")
                or (k.startswith(PREFIXES_SAISIE) and k not in NON_CONSERVES and not k.startswith("p_app_"))):
            st.session_state[k] = st.session_state[k]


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


def section_note_globale(num):
    """Section « Note de calcul » en bas des pages de calcul : identification du projet,
    modules mémorisés (à inclure ou non) et bouton unique de génération du PDF."""
    section(num, "Note de calcul globale",
            "Un PDF unique regroupe tous les modules calculés pendant la session : page de garde, sommaire, "
            "hypothèses, formules, tableaux, schémas et pagination.", "sec-note")
    st.session_state.setdefault("pj_indice", "A")
    c1, c2 = st.columns([1.35, 1], gap="medium")
    with c1:
        with st.container(border=True):
            panneau_titre("Identification du projet")
            a, b = st.columns(2)
            a.text_input("Projet / ouvrage", key="pj_projet", placeholder="Ex. : Immeuble R+3 — Sfax")
            b.text_input("Élément étudié", key="pj_element", placeholder="Ex. : Poutre P1, niveau +3,06")
            a, b = st.columns(2)
            a.text_input("Maître d'ouvrage", key="pj_mo")
            b.text_input("Auteur / ingénieur", key="pj_auteur")
            a, b = st.columns([2, 1])
            a.text_input("Référence du document", key="pj_ref", placeholder="NC-001")
            b.text_input("Indice", key="pj_indice")
    with c2:
        with st.container(border=True):
            panneau_titre("Modules mémorisés")
            rap = _rapport()
            if rap:
                for k in ORDRE:
                    if k in rap:
                        st.session_state.setdefault(f"inclure_{k}", True)
                        st.checkbox(LIBELLES[k], key=f"inclure_{k}", help=rap[k].resume)
            else:
                st.caption("Aucun calcul pour l'instant.")
            bouton_note_globale("note")


def pied_de_page():
    st.markdown(
        f"<div class='footer'><b>{APP_NOM}</b> v{APP_VERSION} · BAEL 91 rév. 99 · Eurocode 2<br>"
        f"Outil d'aide au calcul : les résultats doivent être vérifiés par un ingénieur qualifié.<br>"
        f"Contact / signalement : <a href='mailto:{CONTACT_EMAIL}' target='_top'>{CONTACT_EMAIL}</a></div>",
        unsafe_allow_html=True)
