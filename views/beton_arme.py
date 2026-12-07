"""
views/beton_arme.py
===================
Module 2 : Béton armé — répartition des armatures transversales (cadres / étriers).
Le chapitre correspondant est enregistré automatiquement dans la note globale.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import ba_armatures as ba
from core import constructeurs as cs
from core import graphiques as gr
from views import ui
from views.ui import fr


def _saisie() -> ba.DonneesCadres:
    with st.container(border=True):
        ui.panneau_titre("Règlement et matériaux")
        norme = st.radio("Règlement de calcul", [ba.NORME_BAEL, ba.NORME_EC2], horizontal=True, key="ba_norme")
        bael = norme == ba.NORME_BAEL
        c1, c2 = st.columns(2)
        fc = c1.selectbox("f_c28 (MPa)" if bael else "f_ck (MPa)",
                          [20.0, 22.0, 25.0, 27.0, 30.0, 35.0, 40.0, 45.0, 50.0], index=2, key="ba_fc")
        fe = c2.selectbox("f_e (MPa)" if bael else "f_yk (MPa)", [235.0, 400.0, 500.0], index=1, key="ba_fe",
                          help="235 : ronds lisses ; 400 / 500 : haute adhérence")
        fiss = "Peu préjudiciable"
        if bael:
            fiss = st.selectbox("Fissuration", list(ba.FISSURATION), key="ba_fiss")
    with st.container(border=True):
        ui.panneau_titre("Géométrie et sollicitation")
        c1, c2 = st.columns(2)
        b = c1.number_input("Largeur b (cm)", 10.0, 200.0, 30.0, 1.0, key="ba_b")
        h = c2.number_input("Hauteur h (cm)", 15.0, 300.0, 50.0, 1.0, key="ba_h")
        c1, c2 = st.columns(2)
        L = c1.number_input("Portée libre L (m)", 0.5, 30.0, 5.0, 0.1, key="ba_L",
                            help="Distance entre nus des appuis (poteaux)")
        Vu = c2.number_input("Effort tranchant V_u (kN)", 1.0, 5000.0, 150.0, 5.0, key="ba_Vu",
                             help="Effort tranchant ultime (ELU) au nu de l'appui")
    with st.container(border=True):
        ui.panneau_titre("Armatures")
        c1, c2 = st.columns(2)
        phi_t = c1.selectbox("Diamètre des cadres Ø_t (mm)", [6, 8, 10], index=1, key="ba_phit")
        n_brins = c2.selectbox("Nombre de brins", [2, 3, 4], key="ba_brins",
                               help="2 : un cadre ; 3 : cadre + épingle ; 4 : cadre + cadre intérieur")
        c1, c2 = st.columns(2)
        phi_l = c1.selectbox("Plus petit Ø longitudinal (mm)", [10, 12, 14, 16, 20, 25, 32], index=2, key="ba_phil")
        enr = c2.number_input("Enrobage (cm)", 1.0, 7.0, 2.5, 0.5, key="ba_c")
    with st.container(border=True):
        ui.panneau_titre("Sismicité")
        sism = st.toggle("Zone sismique — zones critiques de resserrement", value=False, key="ba_sism")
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
        return (f"<div class='encadre'><span class='crit'>Zone critique</span> — sur {R.l_critique:.0f} cm à chaque "
                f"extrémité : 1<sup>er</sup> cadre à <b>5 cm</b> du nu, puis <b>{g_c.nombre - 1} × "
                f"{g_c.espacement:.1f} cm</b> soit <b>{g_c.nombre} cadres</b> par extrémité.<br>"
                f"<b>Zone courante</b> — <b>{g_m.nombre} cadres</b> espacés de <b>{g_m.espacement:.1f} cm</b>.<br>"
                f"<b>Total : {R.n_total} cadres Ø{D.phi_t}</b> ({D.n_brins} brins).</div>")
    morceaux = []
    for i, g in enumerate(R.groupes_demi):
        morceaux.append(f"1<sup>er</sup> cadre à <b>{g.espacement:.1f} cm</b>" if i == 0
                        else f"<b>{g.nombre} × {g.espacement:g} cm</b>")
    n_demi = sum(g.nombre for g in R.groupes_demi)
    return (f"<div class='encadre'><b>Demi-poutre</b> (de l'appui vers la mi-travée) : "
            + " → ".join(morceaux) + f" ({n_demi} cadres), puis <b>répartition symétrique</b>.<br>"
            f"<b>Total : {R.n_total} cadres Ø{D.phi_t}</b> ({D.n_brins} brins).</div>")


def page():
    ui.hero("Module 2 · Béton armé", "Armatures transversales — cadres et étriers",
            "Espacement initial, conditions réglementaires, répartition de Caquot ou parasismique "
            "(RPA 99/2003, EC8), plan de ferraillage et métré.",
            [("Données et résultats", "sec-1"), ("Plans", "sec-2"), ("Justifications", "sec-3"),
             ("Note de calcul", "sec-note")])
    ui.section(1, "Données et résultats principaux",
               "Les résultats sont recalculés instantanément à chaque modification des données.",
               "sec-1", separateur=False)
    col_in, col_out = st.columns([1, 1.75], gap="medium")
    with col_in:
        D = _saisie()
    try:
        R = ba.calculer_cadres(D)
    except ValueError as e:
        col_out.error(str(e))
        ui.section_note_globale(2)
        return
    bael = D.norme == ba.NORME_BAEL
    with col_out:
        with st.container(border=True):
            ui.panneau_titre("Résultats principaux")
            for a in R.alertes:
                st.warning(a)
            beton = (("τ_u / τ̄_u", f"{fr(R.tau_u, 2)} / {fr(R.tau_lim, 2)}", " MPa") if bael
                     else ("V_Rd,max", fr(R.VRd_max, 1), " kN"))
            ui.kpis([("Nombre total de cadres", R.n_total, "", "critique", f"Ø{D.phi_t} — {D.n_brins} brins"),
                     ("Espacement initial S_t0", fr(R.St0, 1), " cm", "critique"),
                     (*beton, "ok" if R.beton_ok else "ko", "Béton vérifié" if R.beton_ok else "Section insuffisante"),
                     ("S_t max réglementaire", fr(R.St_max, 1), " cm"),
                     ("Section A_t", fr(R.At, 2), " cm²"),
                     ("Poids d'acier", fr(R.poids_total, 2), " kg", None, f"L dév. = {fr(R.L_dev_cadre, 1)} cm")])
        with st.container(border=True):
            ui.panneau_titre("Plan de répartition")
            st.markdown(_plan_html(R), unsafe_allow_html=True)
            st.write("")
            ui.tableau(pd.DataFrame([{"Zone": g.zone, "Nombre de cadres": g.nombre,
                                      "Espacement (cm)": round(g.espacement, 1),
                                      "1er cadre du groupe à (cm)": round(g.x_debut, 1)} for g in R.groupes_demi]))

    ui.section(2, "Plan de ferraillage",
               "Élévation, coupe transversale et contrôle de l'espacement disposé par rapport à l'espacement requis.",
               "sec-2")
    with st.container(border=True):
        ui.panneau_titre("Plan de ferraillage — élévation")
        st.caption("Survolez ou touchez un cadre pour lire sa position exacte et l'espacement.")
        ui.graphique(gr.fig_ferraillage(R), key="fig_ferr")
    c1, c2 = st.columns([1, 1.7], gap="medium")
    with c1:
        with st.container(border=True):
            ui.panneau_titre("Coupe transversale")
            ui.graphique(gr.fig_coupe(R), key="fig_coupe")
    with c2:
        with st.container(border=True):
            ui.panneau_titre("Contrôle : espacement disposé / requis")
            st.caption("Hypothèse : charge uniforme, V(x) = V_u·(1 − 2x/L).")
            ui.graphique(gr.fig_espacements(R, ba.espacement_requis), key="fig_esp")

    ui.section(3, "Justifications et métré",
               "Vérifications réglementaires, calcul détaillé étape par étape, métré d'acier et positions.",
               "sec-3")
    t1, t2, t3, t4 = st.tabs(["Vérifications", "Calcul détaillé", "Métré", "Positions des cadres"])
    with t1:
        ui.verifications(R.verifications)
    with t2:
        ui.afficher_etapes(R.etapes)
    with t3:
        ui.tableau(pd.DataFrame({"Élément": [f"Ensemble n° {i}" for i in range(1, len(R.detail_dev) + 1)],
                                 "Longueur développée": R.detail_dev}))
        ui.kpis([("Longueur développée / ensemble", fr(R.L_dev_cadre, 1), " cm"),
                 ("Longueur totale", fr(R.n_total * R.L_dev_cadre / 100, 2), " m"),
                 (f"Masse linéique Ø{D.phi_t}", fr(ba.masse_lineique(D.phi_t), 3), " kg/m"),
                 ("Poids total", fr(R.poids_total, 2), " kg", "critique")])
    with t4:
        ui.tableau(pd.DataFrame({
            "N°": range(1, R.n_total + 1), "Position (cm)": [round(p, 1) for p in R.positions],
            "Espacement préc. (cm)": [None] + [round(R.positions[i] - R.positions[i - 1], 1)
                                              for i in range(1, R.n_total)],
            "Zone": R.zones}), hauteur=320)
    ui.enregistrer(cs.rapport_cadres(R))
    ui.section_note_globale(4)
