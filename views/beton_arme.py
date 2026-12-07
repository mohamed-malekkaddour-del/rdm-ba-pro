"""
views/beton_arme.py
===================
Module 2 : Béton armé — répartition des armatures transversales (cadres / étriers).
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import ba_armatures as ba
from core import graphiques as gr
from core import graphiques_mpl as gm
from core.pdf_export import NoteDeCalcul, avertissement
from views import ui


def _saisie() -> ba.DonneesCadres:
    ui.titre_section("Données")
    norme = st.radio("Règlement de calcul", [ba.NORME_BAEL, ba.NORME_EC2], horizontal=True, key="ba_norme")
    c1, c2 = st.columns(2)
    b = c1.number_input("Largeur b (cm)", 10.0, 200.0, 30.0, 1.0, key="ba_b")
    h = c2.number_input("Hauteur h (cm)", 15.0, 300.0, 50.0, 1.0, key="ba_h")
    c1, c2 = st.columns(2)
    L = c1.number_input("Portée libre L (m)", 0.5, 30.0, 5.0, 0.1, key="ba_L",
                        help="Distance entre nus des appuis (poteaux)")
    Vu = c2.number_input("Effort tranchant V_u (kN)", 1.0, 5000.0, 150.0, 5.0, key="ba_Vu",
                         help="Effort tranchant ultime maximal au nu de l'appui (ELU)")
    lbl_fc = "f_c28 (MPa)" if norme == ba.NORME_BAEL else "f_ck (MPa)"
    lbl_fe = "f_e (MPa)" if norme == ba.NORME_BAEL else "f_yk (MPa)"
    c1, c2 = st.columns(2)
    fc = c1.selectbox(lbl_fc, [20.0, 22.0, 25.0, 27.0, 30.0, 35.0, 40.0, 45.0, 50.0], index=2, key="ba_fc")
    fe = c2.selectbox(lbl_fe, [235.0, 400.0, 500.0], index=1, key="ba_fe",
                      help="235 : ronds lisses FeE235 ; 400 / 500 : haute adhérence")
    ui.titre_section("Armatures")
    c1, c2 = st.columns(2)
    phi_t = c1.selectbox("Diamètre des cadres Ø_t (mm)", [6, 8, 10], index=1, key="ba_phit")
    n_brins = c2.selectbox("Nombre de brins", [2, 3, 4], index=0, key="ba_brins",
                           help="2 : un cadre ; 3 : cadre + épingle ; 4 : cadre + cadre intérieur")
    c1, c2 = st.columns(2)
    phi_l = c1.selectbox("Plus petit Ø longitudinal (mm)", [10, 12, 14, 16, 20, 25, 32], index=2, key="ba_phil")
    enr = c2.number_input("Enrobage (cm)", 1.0, 7.0, 2.5, 0.5, key="ba_c")
    fiss = "Peu préjudiciable"
    if norme == ba.NORME_BAEL:
        fiss = st.selectbox("Fissuration", list(ba.FISSURATION), key="ba_fiss")
    ui.titre_section("Sismicité")
    sism = st.toggle("🌍 Zone sismique (zones critiques de resserrement)", value=False, key="ba_sism")
    regle = ba.SISMIQUE_RPA
    if sism:
        regle = st.radio("Règles parasismiques", [ba.SISMIQUE_RPA, ba.SISMIQUE_EC8], horizontal=True,
                         key="ba_regle")
    return ba.DonneesCadres(b=b, h=h, L=L, fc28=fc, fe=fe, phi_t=int(phi_t), n_brins=int(n_brins), Vu=Vu,
                            phi_l=float(phi_l), enrobage=enr, norme=norme, fissuration=fiss,
                            sismique=sism, regle_sismique=regle)


def _plan_html(R: ba.ResultatCadres) -> str:
    D = R.donnees
    if D.sismique:
        g_c, g_m = R.groupes_demi
        return (f"<div class='plan'>"
                f"🔶 <b>Zone critique</b> (sur {R.l_critique:.0f} cm à chaque extrémité) : "
                f"1<sup>er</sup> cadre à <b>5 cm</b> du nu, puis <b>{g_c.nombre - 1} espacements de "
                f"{g_c.espacement:.1f} cm</b> → <b>{g_c.nombre} cadres</b> par extrémité.<br>"
                f"🔷 <b>Zone courante</b> : <b>{g_m.nombre} cadres</b> espacés de <b>{g_m.espacement:.1f} cm</b>.<br>"
                f"✅ <b>Total : {R.n_total} cadres Ø{D.phi_t}</b> ({D.n_brins} brins)</div>")
    lignes = []
    for g in R.groupes_demi:
        if g.nombre == 1 and g is R.groupes_demi[0]:
            lignes.append(f"1<sup>er</sup> cadre à <b>{g.espacement:.1f} cm</b> du nu de l'appui")
        else:
            lignes.append(f"<b>{g.nombre} × {g.espacement:g} cm</b>")
    n_demi = sum(g.nombre for g in R.groupes_demi)
    return (f"<div class='plan'>📐 <b>Demi-poutre (de l'appui vers la mi-travée)</b> : "
            + " → ".join(lignes)
            + f" &nbsp;({n_demi} cadres), puis <b>répartition symétrique</b>.<br>"
            f"✅ <b>Total : {R.n_total} cadres Ø{D.phi_t}</b> ({D.n_brins} brins)</div>")


def _tableau_plan(R: ba.ResultatCadres) -> pd.DataFrame:
    rows = []
    for g in R.groupes_demi:
        rows.append({"Zone": g.zone, "Nombre de cadres": g.nombre,
                     "Espacement (cm)": round(g.espacement, 1),
                     "1er cadre du groupe à (cm)": round(g.x_debut, 1)})
    return pd.DataFrame(rows)


def page():
    ui.bandeau("🧱 Béton armé — Cadres et étriers",
               "Espacement initial, conditions réglementaires, répartition de Caquot ou parasismique, "
               "schéma de ferraillage et métré.", ["BAEL 91 rév. 99", "Eurocode 2", "RPA 99/2003 · EC8"])
    col_in, col_out = st.columns([1, 1.7], gap="large")
    with col_in:
        D = _saisie()
    try:
        R = ba.calculer_cadres(D)
    except ValueError as e:
        with col_out:
            st.error(str(e))
        return

    with col_out:
        ui.titre_section("Résultats")
        for a in R.alertes:
            st.warning(a, icon="⚠️")
        m = st.columns(4)
        m[0].metric("Nombre total de cadres", f"{R.n_total}")
        m[1].metric("Espacement initial S_t0", f"{ui.fr(R.St0, 1)} cm")
        m[2].metric("Section A_t", f"{ui.fr(R.At, 2)} cm²", help=f"{D.n_brins} brins Ø{D.phi_t}")
        m[3].metric("Poids d'acier", f"{ui.fr(R.poids_total, 2)} kg")
        m = st.columns(4)
        if D.norme == ba.NORME_BAEL:
            m[0].metric("τ_u", f"{ui.fr(R.tau_u, 3)} MPa")
            m[1].metric("τ̄_u (limite)", f"{ui.fr(R.tau_lim, 2)} MPa",
                        delta="OK" if R.beton_ok else "Dépassée", delta_color="normal" if R.beton_ok else "inverse")
        else:
            m[0].metric("V_Rd,max", f"{ui.fr(R.VRd_max, 1)} kN",
                        delta="OK" if R.beton_ok else "Dépassée", delta_color="normal" if R.beton_ok else "inverse")
            m[1].metric("cot θ retenu", f"{ui.fr(R.cot_theta, 2)}")
        m[2].metric("S_t max réglementaire", f"{ui.fr(R.St_max, 1)} cm")
        m[3].metric("Longueur dév. / cadre", f"{ui.fr(R.L_dev_cadre, 1)} cm")

        ui.titre_section("Plan de répartition")
        st.markdown(_plan_html(R), unsafe_allow_html=True)
        st.dataframe(_tableau_plan(R), hide_index=True, **ui.PLEINE_LARGEUR)

    ui.titre_section("Schéma de ferraillage (élévation)")
    st.caption("Survolez ou touchez un cadre pour lire sa position exacte et l'espacement.")
    ui.graphique(gr.fig_ferraillage(R), key="fig_ferr")

    c1, c2 = st.columns([1, 1.6], gap="large")
    with c1:
        ui.titre_section("Coupe transversale")
        ui.graphique(gr.fig_coupe(R), key="fig_coupe")
    with c2:
        ui.titre_section("Contrôle : espacement disposé vs requis")
        st.caption("Hypothèse : charge uniforme, V(x) = V_u·(1 − 2x/L).")
        ui.graphique(gr.fig_espacements(R, ba.espacement_requis), key="fig_esp")

    t1, t2, t3, t4 = st.tabs(["✅ Vérifications", "🧮 Calcul détaillé", "📦 Métré", "📍 Positions"])
    with t1:
        ui.verifications(R.verifications)
    with t2:
        ui.afficher_etapes(R.etapes)
    with t3:
        for d in R.detail_dev:
            st.markdown(f"- {d}")
        m = st.columns(3)
        m[0].metric("Longueur développée (ensemble)", f"{ui.fr(R.L_dev_cadre, 1)} cm")
        m[1].metric("Longueur totale", f"{ui.fr(R.n_total * R.L_dev_cadre / 100, 2)} m")
        m[2].metric("Masse linéique Ø" + str(D.phi_t), f"{ui.fr(ba.masse_lineique(D.phi_t), 3)} kg/m")
        st.info(f"**Poids total des cadres : {ui.fr(R.poids_total, 2)} kg** "
                f"({R.n_total} × {ui.fr(R.L_dev_cadre / 100, 3)} m × "
                f"{ui.fr(ba.masse_lineique(D.phi_t), 3)} kg/m)", icon="⚖️")
    with t4:
        pos = pd.DataFrame({"N°": range(1, R.n_total + 1),
                            "Position (cm)": [round(p, 1) for p in R.positions],
                            "Espacement préc. (cm)": [None] + [round(R.positions[i] - R.positions[i - 1], 1)
                                                               for i in range(1, R.n_total)],
                            "Zone": R.zones})
        st.dataframe(pos, hide_index=True, height=320, **ui.PLEINE_LARGEUR)

    projet, auteur = ui.champs_projet("ba")
    if st.button("📝 Générer la note de calcul PDF", key="ba_pdf_btn"):
        st.session_state["ba_pdf"] = _note_pdf(R, projet, auteur)
    if st.session_state.get("ba_pdf"):
        ui.bouton_pdf(st.session_state["ba_pdf"], "note_calcul_cadres.pdf", "ba_pdf_dl")


def _note_pdf(R: ba.ResultatCadres, projet: str, auteur: str) -> bytes:
    D = R.donnees
    pdf = NoteDeCalcul(f"Armatures transversales d'une poutre — {D.norme}", projet, auteur)
    pdf.titre_section("1. Hypothèses")
    hyp = [("Section b × h", f"{D.b:g} × {D.h:g} cm"), ("Portée libre L", f"{D.L:g} m"),
           ("Béton", f"{'f_c28' if D.norme == ba.NORME_BAEL else 'f_ck'} = {D.fc28:g} MPa"),
           ("Acier", f"{'f_e' if D.norme == ba.NORME_BAEL else 'f_yk'} = {D.fe:g} MPa"),
           ("Effort tranchant V_u", f"{D.Vu:g} kN"),
           ("Cadres", f"Ø{D.phi_t} — {D.n_brins} brins — enrobage {D.enrobage:g} cm"),
           ("Ø longitudinal min.", f"{D.phi_l:g} mm"),
           ("Zone sismique", D.regle_sismique if D.sismique else "Non")]
    if D.norme == ba.NORME_BAEL:
        hyp.append(("Fissuration", D.fissuration))
    pdf.tableau(hyp, ("Paramètre", "Valeur"), (70, 110))
    pdf.titre_section("2. Calcul détaillé")
    pdf.etapes(R.etapes)
    pdf.titre_section("3. Vérifications")
    pdf.verifications(R.verifications)
    pdf.titre_section("4. Plan de répartition")
    pdf.tableau([(g.zone, g.nombre, f"{g.espacement:.1f}", f"{g.x_debut:.1f}") for g in R.groupes_demi],
                ("Zone", "Nb cadres", "Espacement (cm)", "1er cadre à (cm)"), (70, 30, 40, 40))
    pdf.paragraphe(f"Nombre total de cadres : {R.n_total} (répartition symétrique par rapport à la mi-travée).",
                   9.5, "B")
    pdf.image_png(gm.png_ferraillage(R), 175)
    pdf.titre_section("5. Métré")
    for d in R.detail_dev:
        pdf.paragraphe("• " + d)
    pdf.tableau([("Longueur développée d'un ensemble", f"{R.L_dev_cadre:.1f} cm"),
                 ("Longueur totale", f"{R.n_total * R.L_dev_cadre / 100:.2f} m"),
                 (f"Masse linéique Ø{D.phi_t}", f"{ba.masse_lineique(D.phi_t):.3f} kg/m"),
                 ("Poids total d'acier (cadres)", f"{R.poids_total:.2f} kg")], ("Poste", "Valeur"), (100, 80))
    for a in R.alertes:
        pdf.paragraphe("⚠ " + a, 9, "B")
    avertissement(pdf)
    return pdf.sortie()
