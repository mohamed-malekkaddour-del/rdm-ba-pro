"""
views/rdm.py
============
Module 1 : Calculateur RDM — sections, poutres sur appuis multiples, flambement d'Euler.
Chaque onglet enregistre automatiquement son chapitre dans la note globale.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from core import constructeurs as cs
from core import flambement as fl
from core import graphiques as gr
from core import poutres as pt
from core import sections as sec
from views import ui
from views.ui import fr

MATERIAUX = {
    "Béton armé — E = 32 000 MPa": 32000.0,
    "Acier S235/S355 — E = 210 000 MPa": 210000.0,
    "Bois lamellé-collé — E = 11 000 MPa": 11000.0,
    "Aluminium — E = 70 000 MPa": 70000.0,
    "Personnalisé": None,
}


def page():
    ui.hero("Module 1 · Résistance des matériaux", "Calculateur RDM",
            "Propriétés géométriques des sections, analyse des poutres sur plusieurs appuis (V, M, flèche) "
            "et flambement d'Euler des poteaux.",
            [("Sections", "sec-1"), ("Poutres", "sec-2"), ("Flambement", "sec-3"), ("Note de calcul", "sec-note")])
    ui.section(1, "Caractéristiques des sections",
               "Sections rectangulaire, circulaire, en T et en I : A, G, I<sub>x</sub>, I<sub>y</sub>, W, i.",
               "sec-1", separateur=False)
    onglet_sections()
    ui.section(2, "Poutres sur appuis",
               "Réactions d'appui, diagrammes V(x) et M(x), déformée et flèche maximale avec les équations "
               "par tronçon.", "sec-2")
    onglet_poutres()
    ui.section(3, "Flambement d'Euler",
               "Charge critique, élancement et contrainte critique selon les conditions d'appui.", "sec-3")
    onglet_flambement()
    ui.section_note_globale(4)


def _defauts():
    """Champs partagés entre onglets, pilotés par session_state (pas de valeur par défaut en double)."""
    for k, v in {"p_I": 312500.0, "f_I": 604.0, "f_A": 28.5}.items():
        st.session_state.setdefault(k, v)


def _materiau(prefixe: str, defaut: int, col):
    mat = col.selectbox("Matériau", list(MATERIAUX), index=defaut, key=f"{prefixe}_mat")
    if MATERIAUX[mat] is None:
        return st.number_input("Module d'Young E (MPa)", 100.0, 500000.0, 30000.0, 100.0, key=f"{prefixe}_E")
    return MATERIAUX[mat]


# =============================================================================
#  Sections
# =============================================================================
def onglet_sections():
    _defauts()
    col_in, col_out = st.columns([1, 1.65], gap="medium")
    with col_in:
        with st.container(border=True):
            ui.panneau_titre("Géométrie de la section")
            type_sec = st.selectbox("Type de section", ["Rectangulaire", "Circulaire", "En T", "En I"],
                                    key="s_type")
            try:
                if type_sec == "Rectangulaire":
                    c1, c2 = st.columns(2)
                    b = c1.number_input("Largeur b (cm)", 1.0, 1000.0, 30.0, 1.0, key="s_rb")
                    h = c2.number_input("Hauteur h (cm)", 1.0, 1000.0, 50.0, 1.0, key="s_rh")
                    res = sec.rectangulaire(b, h)
                elif type_sec == "Circulaire":
                    c1, c2 = st.columns(2)
                    D = c1.number_input("Diamètre D (cm)", 1.0, 1000.0, 40.0, 1.0, key="s_cD")
                    d = c2.number_input("Ø intérieur d (cm) — 0 = plein", 0.0, 999.0, 0.0, 1.0, key="s_cd")
                    if d >= D:
                        st.error("Le diamètre intérieur doit être inférieur à D.")
                        return
                    res = sec.circulaire(D, d)
                elif type_sec == "En T":
                    c1, c2 = st.columns(2)
                    b = c1.number_input("Largeur de table b (cm)", 1.0, 1000.0, 80.0, 1.0, key="s_tb")
                    h = c2.number_input("Hauteur totale h (cm)", 1.0, 1000.0, 50.0, 1.0, key="s_th")
                    c1, c2 = st.columns(2)
                    b0 = c1.number_input("Largeur d'âme b₀ (cm)", 1.0, 1000.0, 25.0, 1.0, key="s_tb0")
                    h0 = c2.number_input("Épaisseur de table h₀ (cm)", 1.0, 1000.0, 12.0, 1.0, key="s_th0")
                    res = sec.en_T(b, h, b0, h0)
                else:
                    c1, c2 = st.columns(2)
                    b = c1.number_input("Largeur des semelles b (cm)", 0.5, 500.0, 15.0, 0.5, key="s_ib")
                    h = c2.number_input("Hauteur totale h (cm)", 1.0, 500.0, 30.0, 0.5, key="s_ih")
                    c1, c2 = st.columns(2)
                    tw = c1.number_input("Épaisseur d'âme t_w (cm)", 0.1, 100.0, 0.71, 0.01, key="s_itw")
                    tf = c2.number_input("Épaisseur de semelle t_f (cm)", 0.1, 100.0, 1.07, 0.01, key="s_itf")
                    res = sec.en_I(b, h, tw, tf)
            except ValueError as e:
                st.error(str(e))
                return
            if st.button("Transférer vers Poutres et Flambement", key="s_use", icon=":material/east:",
                         **ui.PLEINE_LARGEUR):
                st.session_state["section_active"] = {"nom": res.nom, "Ix": res.Ix, "I_min": res.I_min, "A": res.A}
                st.session_state["p_I"] = float(res.Ix)
                st.session_state["f_I"] = float(res.I_min)
                st.session_state["f_A"] = float(res.A)
                st.toast(f"Section {res.nom.lower()} transférée : Ix = {fr(res.Ix, 0)} cm⁴")
    with col_out:
        with st.container(border=True):
            ui.panneau_titre("Résultats")
            ui.kpis([("Aire A", fr(res.A), " cm²"), ("y_G (depuis la base)", fr(res.yG), " cm"),
                     ("z_G (depuis la gauche)", fr(res.zG), " cm"), ("Inertie I_x", fr(res.Ix, 0), " cm⁴"),
                     ("Inertie I_y", fr(res.Iy, 0), " cm⁴"), ("Module W_x,min", fr(res.Wx, 1), " cm³")])
            ui.astuce(f"<b>W = I / v</b> : module de résistance (de flexion). v = distance de G à la fibre la plus "
                      f"éloignée = max({fr(res.v_sup)} ; {fr(res.v_inf)}) cm, d'où W<sub>x,min</sub> = "
                      f"{fr(res.Ix, 0)} / {fr(max(res.v_sup, res.v_inf))} = {fr(res.Wx, 1)} cm³. "
                      f"Contrainte maximale de flexion : <b>σ = M / W</b> — plus W est grand, plus la section "
                      f"résiste.")
            ui.graphique(gr.fig_section(res), key="fig_section")
    t_a, t_b = st.tabs(["Tableau de synthèse", "Calcul détaillé"])
    with t_a:
        ui.tableau(pd.DataFrame({
            "Grandeur": ["Aire", "Centre de gravité y_G / z_G", "v sup. / v inf.", "I_x", "I_y", "W_x,min", "W_y",
                         "Rayons de giration i_x / i_y"],
            "Valeur": [f"{fr(res.A)} cm²", f"{fr(res.yG)} / {fr(res.zG)} cm", f"{fr(res.v_sup)} / {fr(res.v_inf)} cm",
                       f"{fr(res.Ix, 1)} cm⁴", f"{fr(res.Iy, 1)} cm⁴", f"{fr(res.Wx, 1)} cm³", f"{fr(res.Wy, 1)} cm³",
                       f"{fr(res.ix)} / {fr(res.iy)} cm"]}))
    with t_b:
        ui.afficher_etapes(res.etapes)
    ui.enregistrer(cs.rapport_sections(res))


# =============================================================================
#  Poutres
# =============================================================================
MODELES_APPUIS = {
    "Articulation + appui simple (isostatique)": [(0.0, "Articulation"), (None, "Appui simple")],
    "Console (encastrée à gauche)": [(0.0, "Encastrement")],
    "Bi-encastrée": [(0.0, "Encastrement"), (None, "Encastrement")],
    "Encastrée + appui simple": [(0.0, "Encastrement"), (None, "Appui simple")],
    "Poutre continue sur 3 appuis": [(0.0, "Articulation"), ("mi", "Appui simple"), (None, "Appui simple")],
    "Poutre continue sur 4 appuis": [(0.0, "Articulation"), ("1/3", "Appui simple"), ("2/3", "Appui simple"),
                                     (None, "Appui simple")],
}


def _saisie_appuis(L: float) -> list:
    """Modèle de départ + tableau éditable : on ajoute / supprime des appuis (2 ou plus) et on
    choisit pour chacun sa position et son type (appui simple, articulation, encastrement)."""
    modele = st.selectbox("Modèle de départ", list(MODELES_APPUIS), key="p_modele",
                          help="Point de départ : modifiez ensuite le tableau librement.")
    lignes = []
    for x, t in MODELES_APPUIS[modele]:
        pos = {"mi": L / 2, "1/3": L / 3, "2/3": 2 * L / 3}.get(x, x) if isinstance(x, str) else x
        lignes.append({"Position x (m)": None if pos is None else round(pos, 3), "Type d'appui": t})
    df = st.data_editor(
        pd.DataFrame(lignes, columns=["Position x (m)", "Type d'appui"]).astype({"Position x (m)": float}),
        num_rows="dynamic", key=f"p_app_{list(MODELES_APPUIS).index(modele)}", hide_index=True,
        column_config={
            "Position x (m)": st.column_config.NumberColumn(min_value=0.0, step=0.1, format="%.2f",
                                                            help="Vide = extrémité droite (x = L)"),
            "Type d'appui": st.column_config.SelectboxColumn(options=pt.TYPES_APPUI, required=True)},
        **ui.PLEINE_LARGEUR)
    st.caption("Ajoutez une ligne (+) pour un appui supplémentaire. Position vide = extrémité droite. "
               "Appui simple : bloque la descente ; articulation : bloque aussi le glissement ; "
               "encastrement : bloque en plus la rotation.")
    appuis = []
    for _, r in df.iterrows():
        t = r.iloc[1] if r.iloc[1] in pt.TYPES_APPUI else pt.APPUI_SIMPLE
        x = L if pd.isna(r.iloc[0]) else float(r.iloc[0])
        appuis.append(pt.Appui(x, t))
    return appuis


def onglet_poutres():
    _defauts()
    col_in, col_out = st.columns([1, 1.65], gap="medium")
    with col_in:
        with st.container(border=True):
            ui.panneau_titre("Système statique et matériau")
            L = st.number_input("Longueur de la poutre L (m)", 0.1, 100.0, 6.0, 0.1, key="p_L")
            E = _materiau("p", 0, st)
            I = st.number_input("Moment d'inertie I (cm⁴)", 1.0, 1e9, step=100.0, key="p_I",
                                help="Renseigné automatiquement par « Transférer » dans l'onglet Sections.")
            sa = st.session_state.get("section_active")
            if sa:
                st.caption(f"Section transférée : {sa['nom']} — I_x = {fr(sa['Ix'], 0)} cm⁴")
            f_ratio = st.select_slider("Flèche admissible L / …", [200, 250, 300, 400, 500], value=250,
                                       key="p_fadm")
        with st.container(border=True):
            ui.panneau_titre("Appuis")
            appuis_saisis = _saisie_appuis(L)
        with st.container(border=True):
            ui.panneau_titre("Chargement")
            st.caption("Charges positives vers le bas. x₂ vide = jusqu'à l'extrémité droite.")
            df_q = st.data_editor(pd.DataFrame({"q (kN/m)": [20.0], "x₁ (m)": [0.0], "x₂ (m)": [None]}, dtype=float),
                                  num_rows="dynamic", key="p_q", **ui.PLEINE_LARGEUR)
            df_p = st.data_editor(pd.DataFrame({"P (kN)": [0.0], "a (m)": [3.0]}, dtype=float),
                                  num_rows="dynamic", key="p_p", **ui.PLEINE_LARGEUR)
    EI = E * 1e3 * I * 1e-8
    reparties = []
    for _, r in df_q.iterrows():
        q, x1, x2 = r.iloc[0], r.iloc[1], r.iloc[2]
        if not pd.isna(q):
            reparties.append(pt.ChargeRepartie(float(q), 0.0 if pd.isna(x1) else float(x1),
                                               L if pd.isna(x2) else float(x2)))
    ponct = [pt.ChargePonctuelle(float(r.iloc[0]), float(r.iloc[1])) for _, r in df_p.dropna().iterrows()]
    hors = any(c.a > L for c in ponct) or any(c.x1 > L for c in reparties)
    try:
        res = pt.analyser_poutre(appuis_saisis, L, EI, ponct, reparties)
    except ValueError as e:
        col_out.error(str(e))
        return
    ponct_aff = [c for c in ponct if abs(c.P) > 0 and 0 <= c.a <= L]
    rep_aff = [pt.ChargeRepartie(c.q, max(0.0, c.x1), min(L, c.x2)) for c in reparties
               if abs(c.q) > 0 and min(L, c.x2) > max(0.0, c.x1)]
    f_adm = L * 1000 / f_ratio
    ok = abs(res.f_max) <= f_adm
    with col_out:
        with st.container(border=True):
            ui.panneau_titre("Schéma mécanique")
            if hors:
                st.warning("Certaines charges sont situées hors de la poutre et ont été ignorées.")
            for a in res.alertes:
                st.warning(a)
            ui.graphique(gr.fig_schema_poutre(res.appuis, L, ponct_aff, rep_aff), key="fig_schema")
            ui.astuce(f"<b>{len(res.appuis)} appui(s)</b> — poutre <b>{res.nature}</b>. " +
                      " · ".join(f"<b>{a.nom}</b> : {a.type.lower()} à x = {fr(a.x, 2)} m" for a in res.appuis))
            cartes = []
            for rc in res.reactions:
                cartes.append((f"Réaction R_{rc.appui.nom}", fr(rc.R), " kN", None, rc.appui.type))
                if rc.appui.type == pt.ENCASTREMENT:
                    cartes.append((f"Moment d'encastrement M_{rc.appui.nom}", fr(rc.M), " kN·m", "critique"))
            ui.kpis(cartes)
            ui.kpis([("|V| max", fr(res.V_max), " kN", "critique"),
                     ("M max en travée (M > 0)", fr(res.M_pos), " kN·m", "critique"),
                     ("M max sur appui (M < 0)", fr(res.M_neg), " kN·m", "critique" if res.M_neg < 0 else None),
                     ("Flèche f max", fr(abs(res.f_max), 2), " mm", "ok" if ok else "ko",
                      f"≤ L/{f_ratio} = {fr(f_adm, 1)} mm" if ok else f"> L/{f_ratio} = {fr(f_adm, 1)} mm"),
                     ("Rigidité EI", fr(EI, 0), " kN·m²")])
    with st.container(border=True):
        ui.panneau_titre("Diagrammes V(x), M(x) et déformée f(x)")
        st.caption("Convention : M > 0 fibre inférieure tendue (tracé vers le bas) ; flèche positive vers le bas.")
        ui.graphique(gr.fig_diagrammes(res), key="fig_diag")
    t_a, t_b = st.tabs(["Calcul détaillé", "Valeurs aux points remarquables"])
    with t_a:
        ui.afficher_etapes(res.etapes)
        ref = pt.formules_cas_simples(res.appuis, L, EI, ponct, reparties)
        if ref:
            st.markdown("**Contrôle par le formulaire (cas de référence)**")
            for r in ref:
                st.latex(r)
    with t_b:
        xs = sorted({0.0, L, res.x_M_max, res.x_f_max, *[t[0] for t in res.troncons]})
        idx = [int(np.argmin(np.abs(res.x - x))) for x in xs]
        ui.tableau(pd.DataFrame({"x (m)": [round(float(res.x[i]), 3) for i in idx],
                                 "V (kN)": [round(float(res.V[i]), 2) for i in idx],
                                 "M (kN·m)": [round(float(res.M[i]), 2) for i in idx],
                                 "f (mm)": [round(float(res.f[i]), 3) for i in idx]}))
    ui.enregistrer(cs.rapport_poutre(res, E, I, ponct_aff, rep_aff, f_ratio))


# =============================================================================
#  Flambement
# =============================================================================
def onglet_flambement():
    _defauts()
    col_in, col_out = st.columns([1, 1.65], gap="medium")
    with col_in:
        with st.container(border=True):
            ui.panneau_titre("Poteau")
            cond = st.selectbox("Conditions d'appui (pied – tête)", list(fl.CONDITIONS_APPUI), key="f_cond")
            L0 = st.number_input("Longueur libre L₀ (m)", 0.1, 100.0, 3.0, 0.1, key="f_L0")
            E = _materiau("f", 1, st)
            c1, c2 = st.columns(2)
            I = c1.number_input("Inertie minimale I_min (cm⁴)", 0.01, 1e9, step=1.0, key="f_I")
            A = c2.number_input("Aire A (cm²)", 0.01, 1e6, step=0.1, key="f_A")
            c1, c2 = st.columns(2)
            fy = c1.number_input("Limite élastique f_y (MPa)", 1.0, 2000.0, 235.0, 5.0, key="f_fy")
            N = c2.number_input("Effort de compression N (kN)", 0.0, 1e6, 100.0, 10.0, key="f_N")
            sa = st.session_state.get("section_active")
            if sa:
                st.caption(f"Section transférée : {sa['nom']} — I_min = {fr(sa['I_min'], 0)} cm⁴")
    try:
        r = fl.charge_critique(cond, L0, E, I, A, N, fy)
    except ValueError as e:
        col_out.error(str(e))
        return
    Ls, Pcr = fl.courbe_Pcr(cond, E, I, 3 * L0, L_min=0.4 * L0)
    stable = N <= 0 or r.coef_securite >= 1
    with col_out:
        with st.container(border=True):
            ui.panneau_titre("Résultats")
            ui.kpis([("Charge critique P_cr", fr(r.Pcr, 1), " kN", "critique"),
                     ("Longueur de flambement L_f", fr(r.Lf, 2), " m", None, f"K = {r.K}"),
                     ("Élancement λ", fr(r.lam, 1), "", None, f"λ_E = {fr(r.lambda_limite, 1)}"),
                     ("Contrainte σ_cr", fr(r.sigma_cr, 1), " MPa", "ok" if r.euler_valide else "ko",
                      "Euler valide" if r.euler_valide else "σ_cr > f_y"),
                     ("Rayon de giration i_min", fr(r.i_min), " cm"),
                     ("P_cr / N", fr(r.coef_securite) if N > 0 else "—", "", "ok" if stable else "ko",
                      "Stable" if stable else "Instable")])
            if not r.euler_valide:
                st.warning(f"σ_cr = {fr(r.sigma_cr, 1)} MPa > f_y = {fr(fy, 0)} MPa : poteau peu élancé "
                           f"(λ < λ_E). La formule d'Euler surestime la résistance (flambement inélastique).")
            g1, g2 = st.columns([2.4, 1])
            with g1:
                ui.graphique(gr.fig_flambement(Ls, Pcr, L0, r.Pcr, N), key="fig_fl")
            with g2:
                ui.graphique(gr.fig_deformee_flambement(cond), key="fig_fl_mode")
                st.caption("Allure du 1er mode de flambement")
    etapes = [
        r"\textbf{1. Longueur de flambement}",
        rf"L_f=K\cdot L_0={r.K}\times{L0:.2f}={r.Lf:.3f}\ \text{{m}}",
        r"\textbf{2. Charge critique d'Euler}",
        rf"P_{{cr}}=\dfrac{{\pi^2\,E\,I_{{min}}}}{{L_f^2}}=\dfrac{{\pi^2\times{E:.0f}\times10^3\times{I:.2f}"
        rf"\times10^{{-8}}}}{{{r.Lf:.3f}^2}}={r.Pcr:.2f}\ \text{{kN}}",
        r"\textbf{3. Contrainte critique et élancement}",
        rf"\sigma_{{cr}}=\dfrac{{P_{{cr}}}}{{A}}={r.sigma_cr:.2f}\ \text{{MPa}}\qquad"
        rf"i_{{min}}=\sqrt{{\dfrac{{I_{{min}}}}{{A}}}}={r.i_min:.2f}\ \text{{cm}}",
        rf"\lambda=\dfrac{{L_f}}{{i_{{min}}}}={r.lam:.1f}\qquad\lambda_E=\pi\sqrt{{\dfrac{{E}}{{f_y}}}}"
        rf"={r.lambda_limite:.1f}",
    ]
    with st.expander("Calcul détaillé", expanded=False):
        ui.afficher_etapes(etapes)
        st.caption("Coefficients K : articulé–articulé 1 ; encastré–libre 2 ; encastré–articulé 0,7 ; "
                   "encastré–encastré 0,5.")
    ui.enregistrer(cs.rapport_flambement(r, Ls, Pcr, etapes))
