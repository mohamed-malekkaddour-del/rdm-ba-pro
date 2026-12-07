"""
views/rdm.py
============
Module 1 : Calculateur RDM — sections, poutres, flambement.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import flambement as fl
from core import graphiques as gr
from core import graphiques_mpl as gm
from core import poutres as pt
from core import sections as sec
from core.pdf_export import NoteDeCalcul, avertissement
from views import ui

MATERIAUX = {
    "Béton (E ≈ 32 000 MPa)": 32000.0,
    "Acier (E = 210 000 MPa)": 210000.0,
    "Bois (E ≈ 11 000 MPa)": 11000.0,
    "Aluminium (E = 70 000 MPa)": 70000.0,
    "Personnalisé": None,
}


def page():
    ui.bandeau("📐 Calculateur RDM", "Propriétés des sections, analyse des poutres isostatiques et "
               "flambement d'Euler — avec le détail des calculs.", ["Sections", "Poutres V · M · f", "Euler"])
    t1, t2, t3 = st.tabs(["🔷 Sections", "📏 Poutres", "🏛️ Flambement"])
    with t1:
        onglet_sections()
    with t2:
        onglet_poutres()
    with t3:
        onglet_flambement()


# =============================================================================
#  Onglet 1 : Sections
# =============================================================================
def onglet_sections():
    col_in, col_out = st.columns([1, 1.6], gap="large")
    with col_in:
        ui.titre_section("Géométrie")
        type_sec = st.selectbox("Type de section", ["Rectangulaire", "Circulaire", "En T", "En I"], key="s_type")
        try:
            if type_sec == "Rectangulaire":
                c1, c2 = st.columns(2)
                b = c1.number_input("Largeur b (cm)", 1.0, 1000.0, 30.0, 1.0, key="s_rb")
                h = c2.number_input("Hauteur h (cm)", 1.0, 1000.0, 50.0, 1.0, key="s_rh")
                res = sec.rectangulaire(b, h)
            elif type_sec == "Circulaire":
                c1, c2 = st.columns(2)
                D = c1.number_input("Diamètre D (cm)", 1.0, 1000.0, 40.0, 1.0, key="s_cD")
                d = c2.number_input("Ø intérieur (cm, 0 = plein)", 0.0, 999.0, 0.0, 1.0, key="s_cd")
                if d >= D:
                    st.error("Le diamètre intérieur doit être inférieur à D.")
                    return
                res = sec.circulaire(D, d)
            elif type_sec == "En T":
                c1, c2 = st.columns(2)
                b = c1.number_input("Largeur table b (cm)", 1.0, 1000.0, 80.0, 1.0, key="s_tb")
                h = c2.number_input("Hauteur totale h (cm)", 1.0, 1000.0, 50.0, 1.0, key="s_th")
                c1, c2 = st.columns(2)
                b0 = c1.number_input("Largeur âme b₀ (cm)", 1.0, 1000.0, 25.0, 1.0, key="s_tb0")
                h0 = c2.number_input("Épaisseur table h₀ (cm)", 1.0, 1000.0, 12.0, 1.0, key="s_th0")
                res = sec.en_T(b, h, b0, h0)
            else:
                c1, c2 = st.columns(2)
                b = c1.number_input("Largeur semelles b (cm)", 0.5, 500.0, 15.0, 0.5, key="s_ib")
                h = c2.number_input("Hauteur totale h (cm)", 1.0, 500.0, 30.0, 0.5, key="s_ih")
                c1, c2 = st.columns(2)
                tw = c1.number_input("Épaisseur âme t_w (cm)", 0.1, 100.0, 0.71, 0.01, key="s_itw")
                tf = c2.number_input("Épaisseur semelle t_f (cm)", 0.1, 100.0, 1.07, 0.01, key="s_itf")
                res = sec.en_I(b, h, tw, tf)
        except ValueError as e:
            st.error(str(e))
            return

        if st.button("➡️ Utiliser cette section dans les onglets Poutres et Flambement",
                     key="s_use", **ui.PLEINE_LARGEUR):
            st.session_state["section_active"] = {"nom": res.nom, "Ix": res.Ix, "Iy": res.Iy, "A": res.A,
                                                  "I_min": res.I_min}
            # Mise à jour des champs des autres onglets (avant leur création dans ce même run)
            st.session_state["p_I"] = float(res.Ix)
            st.session_state["f_I"] = float(res.I_min)
            st.session_state["f_A"] = float(res.A)
            st.toast(f"Section {res.nom.lower()} transmise : Ix = {ui.fr(res.Ix, 0)} cm⁴", icon="✅")

    with col_out:
        ui.titre_section("Résultats")
        m = st.columns(3)
        m[0].metric("Aire A", f"{ui.fr(res.A)} cm²")
        m[1].metric("Centre de gravité y_G", f"{ui.fr(res.yG)} cm", help="Mesuré depuis la fibre inférieure")
        m[2].metric("z_G", f"{ui.fr(res.zG)} cm", help="Mesuré depuis le bord gauche")
        m = st.columns(3)
        m[0].metric("Inertie I_x", f"{ui.fr(res.Ix, 1)} cm⁴")
        m[1].metric("Inertie I_y", f"{ui.fr(res.Iy, 1)} cm⁴")
        m[2].metric("Module W_x,min", f"{ui.fr(res.Wx, 1)} cm³", help="W = I / v_max")
        ui.graphique(gr.fig_section(res), key="fig_section")
        tab = pd.DataFrame({
            "Grandeur": ["v sup. (G → fibre sup.)", "v inf. (G → fibre inf.)", "Rayon de giration i_x",
                         "Rayon de giration i_y", "Module W_y"],
            "Valeur": [f"{ui.fr(res.v_sup)} cm", f"{ui.fr(res.v_inf)} cm", f"{ui.fr(res.ix)} cm",
                       f"{ui.fr(res.iy)} cm", f"{ui.fr(res.Wy, 1)} cm³"],
        })
        st.dataframe(tab, hide_index=True, **ui.PLEINE_LARGEUR)

    with st.expander("🧮 Détail du calcul étape par étape", expanded=False):
        ui.afficher_etapes(res.etapes)

    projet, auteur = ui.champs_projet("sec")
    if st.button("📝 Générer la note de calcul PDF", key="sec_pdf_btn"):
        pdf = NoteDeCalcul(f"Propriétés géométriques — section {res.nom.lower()}", projet, auteur)
        pdf.titre_section("1. Hypothèses")
        pdf.paragraphe("Section homogène. Origine au coin inférieur gauche du rectangle enveloppe. "
                       "Application du théorème de Huygens pour les sections composées.")
        pdf.titre_section("2. Schéma de la section")
        pdf.image_png(gm.png_section(res), 90)
        pdf.titre_section("3. Résultats")
        pdf.tableau([("Aire A", f"{ui.fr(res.A)} cm²"), ("y_G / z_G", f"{ui.fr(res.yG)} / {ui.fr(res.zG)} cm"),
                     ("I_x", f"{ui.fr(res.Ix, 1)} cm⁴"), ("I_y", f"{ui.fr(res.Iy, 1)} cm⁴"),
                     ("W_x,min", f"{ui.fr(res.Wx, 1)} cm³"),
                     ("i_x / i_y", f"{ui.fr(res.ix)} / {ui.fr(res.iy)} cm")],
                    ("Grandeur", "Valeur"), (90, 90))
        pdf.titre_section("4. Détail des calculs")
        pdf.etapes(res.etapes)
        avertissement(pdf)
        st.session_state["sec_pdf"] = pdf.sortie()
    if st.session_state.get("sec_pdf"):
        ui.bouton_pdf(st.session_state["sec_pdf"], "note_calcul_section.pdf", "sec_pdf_dl")


# =============================================================================
#  Onglet 2 : Poutres
# =============================================================================
def _defauts():
    """Valeurs initiales des champs partagés entre onglets (pilotés par session_state)."""
    for k, v in {"p_I": 312500.0, "f_I": 604.0, "f_A": 28.5}.items():
        st.session_state.setdefault(k, v)


def onglet_poutres():
    _defauts()
    col_in, col_out = st.columns([1, 1.6], gap="large")
    with col_in:
        ui.titre_section("Système et matériau")
        type_appui = st.radio("Conditions d'appui", [pt.APPUIS_SIMPLES, pt.CONSOLE], key="p_type",
                              horizontal=False)
        L = st.number_input("Portée L (m)", 0.1, 100.0, 6.0, 0.1, key="p_L")
        mat = st.selectbox("Matériau", list(MATERIAUX), key="p_mat")
        c1, c2 = st.columns(2)
        if MATERIAUX[mat] is None:
            E = c1.number_input("E (MPa)", 100.0, 500000.0, 30000.0, 100.0, key="p_E")
        else:
            E = MATERIAUX[mat]
            c1.number_input("E (MPa)", value=E, disabled=True, key=f"p_E_{mat}")
        sa = st.session_state.get("section_active")
        I = c2.number_input("Inertie I (cm⁴)", 1.0, 1e9, step=100.0, key="p_I",
                            help="Valeur transmise depuis l'onglet Sections si vous avez cliqué sur « Utiliser »")
        if sa:
            st.caption(f"ℹ️ Section active : {sa['nom']} — Ix = {ui.fr(sa['Ix'], 0)} cm⁴")
        EI = E * 1e3 * I * 1e-8      # kN·m²

        ui.titre_section("Chargement (pondéré ou non, au choix)")
        st.caption("Charges positives vers le bas. Ajoutez ou supprimez des lignes avec le tableau. "
                   "x₂ vide = jusqu'à l'extrémité droite.")
        st.markdown("**Charges réparties**")
        df_q = st.data_editor(
            pd.DataFrame({"q (kN/m)": [20.0], "x₁ (m)": [0.0], "x₂ (m)": [None]}, dtype=float),
            num_rows="dynamic", key="p_q", **ui.PLEINE_LARGEUR,
            column_config={"q (kN/m)": st.column_config.NumberColumn(format="%.2f"),
                           "x₁ (m)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
                           "x₂ (m)": st.column_config.NumberColumn(min_value=0.0, format="%.2f")})
        st.markdown("**Charges ponctuelles**")
        df_p = st.data_editor(
            pd.DataFrame({"P (kN)": [0.0], "a (m)": [3.0]}, dtype=float),
            num_rows="dynamic", key="p_p", **ui.PLEINE_LARGEUR,
            column_config={"P (kN)": st.column_config.NumberColumn(format="%.2f"),
                           "a (m)": st.column_config.NumberColumn(min_value=0.0, format="%.2f")})
        f_adm_ratio = st.select_slider("Flèche admissible L/…", [200, 250, 300, 400, 500], value=250,
                                       key="p_fadm")

    reparties = []
    for _, r in df_q.iterrows():
        q, x1, x2 = r.iloc[0], r.iloc[1], r.iloc[2]
        if pd.isna(q):
            continue
        reparties.append(pt.ChargeRepartie(float(q), 0.0 if pd.isna(x1) else float(x1),
                                           L if pd.isna(x2) else float(x2)))
    ponctuelles = [pt.ChargePonctuelle(float(r.iloc[0]), float(r.iloc[1]))
                   for _, r in df_p.dropna().iterrows()]
    hors = [c for c in ponctuelles if c.a > L] + [c for c in reparties if c.x1 > L]
    try:
        res = pt.analyser_poutre(type_appui, L, EI, ponctuelles, reparties)
    except ValueError as e:
        with col_out:
            st.error(str(e))
        return
    ponct_aff = [c for c in ponctuelles if abs(c.P) > 0 and 0 <= c.a <= L]
    rep_aff = [pt.ChargeRepartie(c.q, max(0, c.x1), min(L, c.x2)) for c in reparties if abs(c.q) > 0]

    with col_out:
        if hors:
            st.warning("Certaines charges sont situées hors de la poutre et ont été ignorées.")
        ui.titre_section("Schéma mécanique")
        ui.graphique(gr.fig_schema_poutre(type_appui, L, ponct_aff, rep_aff), key="fig_schema")
        m = st.columns(4)
        m[0].metric("Réaction R_A", f"{ui.fr(res.RA)} kN")
        if type_appui == pt.APPUIS_SIMPLES:
            m[1].metric("Réaction R_B", f"{ui.fr(res.RB)} kN")
        else:
            m[1].metric("Moment d'encastrement M_A", f"{ui.fr(res.MA)} kN·m")
        m[2].metric("|V|max", f"{ui.fr(res.V_max)} kN")
        m[3].metric("M max", f"{ui.fr(res.M_max)} kN·m", help=f"à x = {res.x_M_max:.3f} m")
        f_adm = L * 1000 / f_adm_ratio
        m = st.columns(3)
        m[0].metric("Flèche f_max", f"{ui.fr(abs(res.f_max), 3)} mm", help=f"à x = {res.x_f_max:.3f} m")
        m[1].metric(f"Flèche admissible L/{f_adm_ratio}", f"{ui.fr(f_adm)} mm",
                    delta="Vérifiée" if abs(res.f_max) <= f_adm else "Non vérifiée",
                    delta_color="normal" if abs(res.f_max) <= f_adm else "inverse")
        m[2].metric("Rigidité EI", f"{ui.fr(EI, 0)} kN·m²")

    ui.titre_section("Diagrammes V(x), M(x) et déformée f(x)")
    st.caption("Convention : M > 0 fibre inférieure tendue, tracé vers le bas ; flèche positive vers le bas.")
    ui.graphique(gr.fig_diagrammes(res), key="fig_diag")

    with st.expander("🧮 Équations étape par étape", expanded=False):
        ui.afficher_etapes(res.etapes)
        ref = pt.formules_cas_simples(type_appui, L, EI, ponctuelles, reparties)
        if ref:
            st.markdown("**Contrôle par le formulaire (cas de référence)**")
            for r in ref:
                st.latex(r)

    projet, auteur = ui.champs_projet("pou")
    if st.button("📝 Générer la note de calcul PDF", key="pou_pdf_btn"):
        pdf = NoteDeCalcul("Analyse d'une poutre isostatique", projet, auteur)
        pdf.titre_section("1. Hypothèses")
        pdf.tableau([("Système", type_appui), ("Portée L", f"{ui.fr(L)} m"), ("Module E", f"{ui.fr(E, 0)} MPa"),
                     ("Inertie I", f"{ui.fr(I, 0)} cm⁴"), ("EI", f"{ui.fr(EI, 0)} kN·m²")],
                    ("Paramètre", "Valeur"), (70, 110))
        lignes = [("Répartie", f"q = {c.q:g} kN/m", f"de {c.x1:g} à {c.x2:g} m") for c in rep_aff]
        lignes += [("Ponctuelle", f"P = {c.P:g} kN", f"à a = {c.a:g} m") for c in ponct_aff]
        if lignes:
            pdf.tableau(lignes, ("Charge", "Intensité", "Position"), (50, 60, 70))
        pdf.titre_section("2. Résultats principaux")
        pdf.tableau([("R_A", f"{ui.fr(res.RA)} kN"),
                     ("R_B" if type_appui == pt.APPUIS_SIMPLES else "M_A",
                      f"{ui.fr(res.RB)} kN" if type_appui == pt.APPUIS_SIMPLES else f"{ui.fr(res.MA)} kN·m"),
                     ("|V|max", f"{ui.fr(res.V_max)} kN"),
                     ("M max", f"{ui.fr(res.M_max)} kN·m à x = {res.x_M_max:.3f} m"),
                     ("f max", f"{ui.fr(abs(res.f_max), 3)} mm à x = {res.x_f_max:.3f} m"),
                     (f"f adm (L/{f_adm_ratio})", f"{ui.fr(f_adm)} mm — "
                      + ("vérifiée" if abs(res.f_max) <= f_adm else "NON vérifiée"))],
                    ("Grandeur", "Valeur"), (60, 120))
        pdf.titre_section("3. Diagrammes")
        pdf.image_png(gm.png_diagrammes(res), 165)
        pdf.titre_section("4. Détail des calculs")
        pdf.etapes(res.etapes)
        avertissement(pdf)
        st.session_state["pou_pdf"] = pdf.sortie()
    if st.session_state.get("pou_pdf"):
        ui.bouton_pdf(st.session_state["pou_pdf"], "note_calcul_poutre.pdf", "pou_pdf_dl")


# =============================================================================
#  Onglet 3 : Flambement
# =============================================================================
def onglet_flambement():
    _defauts()
    col_in, col_out = st.columns([1, 1.6], gap="large")
    sa = st.session_state.get("section_active")
    with col_in:
        ui.titre_section("Poteau")
        cond = st.selectbox("Conditions d'appui (pied – tête)", list(fl.CONDITIONS_APPUI), key="f_cond")
        L0 = st.number_input("Longueur libre L₀ (m)", 0.1, 100.0, 3.0, 0.1, key="f_L0")
        mat = st.selectbox("Matériau", list(MATERIAUX), index=1, key="f_mat")
        c1, c2 = st.columns(2)
        if MATERIAUX[mat] is None:
            E = c1.number_input("E (MPa)", 100.0, 500000.0, 210000.0, 100.0, key="f_E")
        else:
            E = MATERIAUX[mat]
            c1.number_input("E (MPa)", value=E, disabled=True, key=f"f_E_{mat}")
        fy = c2.number_input("Limite élastique f_y (MPa)", 1.0, 2000.0, 235.0, 5.0, key="f_fy",
                             help="Sert à vérifier la validité d'Euler (σ_cr ≤ f_y)")
        c1, c2 = st.columns(2)
        I = c1.number_input("Inertie minimale I_min (cm⁴)", 0.01, 1e9, step=1.0, key="f_I")
        A = c2.number_input("Aire A (cm²)", 0.01, 1e6, step=0.1, key="f_A")
        if sa:
            st.caption(f"ℹ️ Section active : {sa['nom']} (I_min = {ui.fr(sa['I_min'], 0)} cm⁴)")
        N = st.number_input("Effort de compression appliqué N (kN, facultatif)", 0.0, 1e6, 100.0, 10.0, key="f_N")
    try:
        r = fl.charge_critique(cond, L0, E, I, A, N, fy)
    except ValueError as e:
        st.error(str(e))
        return
    Ls, Pcr = fl.courbe_Pcr(cond, E, I, 3 * L0, L_min=0.4 * L0)
    with col_out:
        ui.titre_section("Résultats")
        m = st.columns(3)
        m[0].metric("Charge critique P_cr", f"{ui.fr(r.Pcr, 1)} kN")
        m[1].metric("Longueur de flambement L_f", f"{ui.fr(r.Lf)} m", help=f"K = {r.K}")
        m[2].metric("Élancement λ", f"{ui.fr(r.lam, 1)}")
        m = st.columns(3)
        m[0].metric("Contrainte critique σ_cr", f"{ui.fr(r.sigma_cr, 1)} MPa")
        m[1].metric("Rayon de giration i_min", f"{ui.fr(r.i_min)} cm")
        if N > 0:
            ok = r.coef_securite >= 1
            m[2].metric("Coefficient P_cr / N", f"{ui.fr(r.coef_securite)}",
                        delta="Stable" if ok else "Instable", delta_color="normal" if ok else "inverse")
        if not r.euler_valide:
            st.warning(f"σ_cr = {ui.fr(r.sigma_cr, 1)} MPa > f_y = {ui.fr(fy, 0)} MPa : le poteau est "
                       f"peu élancé (λ < λ_E = {ui.fr(r.lambda_limite, 1)}). La formule d'Euler surestime "
                       "la résistance : la ruine se fait par plastification / flambement inélastique.")
        g1, g2 = st.columns([2, 1])
        with g1:
            ui.graphique(gr.fig_flambement(Ls, Pcr, L0, r.Pcr, N), key="fig_fl")
        with g2:
            ui.graphique(gr.fig_deformee_flambement(cond), key="fig_fl_mode")
            st.caption("Allure du 1er mode de flambement")

    etapes = [
        rf"L_f=K\cdot L_0={r.K}\times{L0:.2f}={r.Lf:.3f}\ \text{{m}}",
        rf"P_{{cr}}=\dfrac{{\pi^2\,E\,I_{{min}}}}{{L_f^2}}=\dfrac{{\pi^2\times{E:.0f}\times10^3\times{I:.2f}"
        rf"\times10^{{-8}}}}{{{r.Lf:.3f}^2}}={r.Pcr:.2f}\ \text{{kN}}",
        rf"\sigma_{{cr}}=\dfrac{{P_{{cr}}}}{{A}}={r.sigma_cr:.2f}\ \text{{MPa}}\qquad"
        rf"i_{{min}}=\sqrt{{\dfrac{{I_{{min}}}}{{A}}}}={r.i_min:.2f}\ \text{{cm}}",
        rf"\lambda=\dfrac{{L_f}}{{i_{{min}}}}={r.lam:.1f}\qquad\lambda_E=\pi\sqrt{{\dfrac{{E}}{{f_y}}}}"
        rf"={r.lambda_limite:.1f}",
    ]
    with st.expander("🧮 Détail du calcul", expanded=False):
        for e in etapes:
            st.latex(e)
        st.markdown("Coefficients **K** : articulé–articulé 1 ; encastré–libre 2 ; "
                    "encastré–articulé 0,7 ; encastré–encastré 0,5.")

    projet, auteur = ui.champs_projet("fl")
    if st.button("📝 Générer la note de calcul PDF", key="fl_pdf_btn"):
        pdf = NoteDeCalcul("Flambement d'Euler d'un poteau", projet, auteur)
        pdf.titre_section("1. Hypothèses")
        pdf.tableau([("Conditions d'appui", f"{cond} (K = {r.K})"), ("L₀", f"{ui.fr(L0)} m"),
                     ("E", f"{ui.fr(E, 0)} MPa"), ("I_min", f"{ui.fr(I)} cm⁴"), ("A", f"{ui.fr(A)} cm²"),
                     ("N", f"{ui.fr(N)} kN"), ("f_y", f"{ui.fr(fy, 0)} MPa")], ("Paramètre", "Valeur"), (70, 110))
        pdf.titre_section("2. Résultats")
        pdf.tableau([("L_f", f"{ui.fr(r.Lf, 3)} m"), ("P_cr", f"{ui.fr(r.Pcr)} kN"),
                     ("σ_cr", f"{ui.fr(r.sigma_cr)} MPa"), ("λ", f"{ui.fr(r.lam, 1)}"),
                     ("P_cr / N", f"{ui.fr(r.coef_securite)}" if N > 0 else "—"),
                     ("Validité d'Euler", "oui (σ_cr ≤ f_y)" if r.euler_valide else "non (σ_cr > f_y)")],
                    ("Grandeur", "Valeur"), (70, 110))
        pdf.image_png(gm.png_flambement(Ls, Pcr, L0, r.Pcr, N), 150)
        pdf.titre_section("3. Détail des calculs")
        pdf.etapes(etapes)
        avertissement(pdf)
        st.session_state["fl_pdf"] = pdf.sortie()
    if st.session_state.get("fl_pdf"):
        ui.bouton_pdf(st.session_state["fl_pdf"], "note_calcul_flambement.pdf", "fl_pdf_dl")
