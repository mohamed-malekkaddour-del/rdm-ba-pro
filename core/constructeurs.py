"""
core/constructeurs.py
=====================
Transforme les résultats de chaque module en un chapitre `ModuleRapport`
de la note de calcul globale (hypothèses, formules, tableaux, figures).
Indépendant de Streamlit : utilisable et testable seul.
"""
from __future__ import annotations

from functools import partial

from core import ba_armatures as ba
from core import graphiques_mpl as gm
from core import poutres as pt
from core.rapport import LIBELLES, Figure, ModuleRapport, Tableau


def fr(x: float, d: int = 2) -> str:
    """Nombre au format français : espace fine pour les milliers, virgule décimale."""
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


# =============================================================================
def rapport_sections(res) -> ModuleRapport:
    geom = {"Rectangulaire": "b × h", "Circulaire": "D", "Tubulaire": "D, d", "En T": "b, h, b₀, h₀",
            "En I": "b, h, t_w, t_f"}
    hyp = [("Type de section", res.nom), ("Encombrement B × H", f"{fr(res.B)} × {fr(res.H)} cm"),
           ("Paramètres géométriques", geom.get(res.nom, "—")),
           ("Repère", "Origine au coin inférieur gauche ; y vers le haut")]
    for k, r in enumerate(res.rects, 1):
        if len(res.rects) > 1:
            hyp.append((f"Rectangle R{k}", f"{fr(r.b)} × {fr(r.h)} cm, base à y = {fr(r.y0)} cm"))
    return ModuleRapport(
        cle="sections", titre=f"{LIBELLES['sections']} ({res.nom[0].lower() + res.nom[1:]})",
        resume=f"A = {fr(res.A)} cm² ; Ix = {fr(res.Ix, 0)} cm⁴",
        normes=["Résistance des matériaux — théorème de Huygens"],
        hypotheses=hyp,
        resultats=[("Aire A", f"{fr(res.A)} cm²"),
                   ("Centre de gravité y_G / z_G", f"{fr(res.yG)} / {fr(res.zG)} cm"),
                   ("Distances aux fibres v_sup / v_inf", f"{fr(res.v_sup)} / {fr(res.v_inf)} cm"),
                   ("Moment d'inertie I_x", f"{fr(res.Ix, 1)} cm⁴"),
                   ("Moment d'inertie I_y", f"{fr(res.Iy, 1)} cm⁴"),
                   ("Module élastique W_x,min", f"{fr(res.Wx, 1)} cm³"),
                   ("Module élastique W_y", f"{fr(res.Wy, 1)} cm³"),
                   ("Rayons de giration i_x / i_y", f"{fr(res.ix)} / {fr(res.iy)} cm")],
        etapes=res.etapes,
        figures=[Figure("Figure — Géométrie de la section et position du centre de gravité G",
                        partial(gm.png_section, res), 95)],
    )


# =============================================================================
def rapport_poutre(res, E: float, I: float, ponctuelles, reparties, f_adm_ratio: int) -> ModuleRapport:
    L = res.L
    f_adm = L * 1000 / f_adm_ratio
    ok = abs(res.f_max) <= f_adm
    charges = [("Répartie", f"q = {fr(c.q)} kN/m", f"de x = {fr(c.x1)} à {fr(c.x2)} m") for c in reparties]
    charges += [("Ponctuelle", f"P = {fr(c.P)} kN", f"à a = {fr(c.a)} m") for c in ponctuelles]
    ref = pt.formules_cas_simples(res.appuis, L, res.EI, ponctuelles, reparties)
    etapes = list(res.etapes)
    if ref:
        etapes += [r"\textbf{5. Contrôle par le formulaire (cas de référence)}"] + ref
    tab_appuis = Tableau("Appuis", ("Appui", "Type", "Position x"),
                         [(a.nom, a.type, f"{fr(a.x)} m") for a in res.appuis], (30, 75, 75))
    resultats = []
    for rc in res.reactions:
        resultats.append((f"Réaction verticale R_{rc.appui.nom}", f"{fr(rc.R)} kN"))
        if rc.appui.type == pt.ENCASTREMENT:
            resultats.append((f"Moment d'encastrement M_{rc.appui.nom}", f"{fr(rc.M)} kN·m"))
    return ModuleRapport(
        cle="poutre", titre=f"{LIBELLES['poutre']} ({res.nature})",
        resume=f"{len(res.appuis)} appui(s), L = {fr(L)} m ; M max = {fr(res.M_max)} kN·m ; "
               f"f max = {fr(abs(res.f_max), 2)} mm",
        normes=["RDM — poutre d'Euler-Bernoulli, méthode des déplacements (rigidité), méthode des coupures"],
        hypotheses=[("Système statique", f"{len(res.appuis)} appui(s) — {res.nature}"), ("Portée L", f"{fr(L)} m"),
                    ("Module d'Young E", f"{fr(E, 0)} MPa"), ("Inertie I", f"{fr(I, 0)} cm⁴"),
                    ("Rigidité EI", f"{fr(res.EI, 0)} kN·m²"),
                    ("Convention", "Charges > 0 vers le bas ; M > 0 fibre inférieure tendue"),
                    ("Flèche admissible", f"L/{f_adm_ratio} = {fr(f_adm)} mm")],
        tableaux=[tab_appuis] + ([Tableau("Chargement appliqué", ("Type", "Intensité", "Position"), charges,
                                          (45, 60, 75))] if charges else []),
        resultats=resultats + [
                   ("Moment positif max (travée)", f"{fr(res.M_pos)} kN·m"),
                   ("Moment négatif max (appuis)", f"{fr(res.M_neg)} kN·m"),
                   ("Effort tranchant |V| max", f"{fr(res.V_max)} kN"),
                   ("Moment fléchissant M max", f"{fr(res.M_max)} kN·m à x = {fr(res.x_M_max, 3)} m"),
                   ("Flèche f max", f"{fr(abs(res.f_max), 3)} mm à x = {fr(res.x_f_max, 3)} m"),
                   ("Contrôle de flèche", f"{'Vérifié' if ok else 'NON vérifié'} : "
                                          f"{fr(abs(res.f_max), 2)} mm ≤ {fr(f_adm)} mm" if ok else
                    f"NON vérifié : {fr(abs(res.f_max), 2)} mm > {fr(f_adm)} mm")],
        etapes=etapes,
        verifications=[(f"Flèche f_max ≤ L/{f_adm_ratio}", ok, f"{fr(abs(res.f_max), 2)} mm / {fr(f_adm)} mm")],
        figures=[Figure("Figure — Schéma mécanique et chargement",
                        partial(gm.png_schema_poutre, res.appuis, L, ponctuelles, reparties), 170),
                 Figure("Figure — Diagrammes de l'effort tranchant V, du moment fléchissant M et de la déformée f",
                        partial(gm.png_diagrammes, res), 165)],
    )


# =============================================================================
def rapport_flambement(r, Ls, Pcr, etapes: list[str]) -> ModuleRapport:
    stable = r.N <= 0 or r.coef_securite >= 1
    rem = []
    if not r.euler_valide:
        rem.append(f"σ_cr = {fr(r.sigma_cr, 1)} MPa > f_y = {fr(r.fy, 0)} MPa : poteau peu élancé "
                   f"(λ < λ_E = {fr(r.lambda_limite, 1)}). La formule d'Euler surestime la résistance "
                   "(flambement inélastique / plastification).")
    verifs = [("Validité d'Euler (σ_cr ≤ f_y)", r.euler_valide,
               f"σ_cr = {fr(r.sigma_cr, 1)} MPa ; f_y = {fr(r.fy, 0)} MPa")]
    if r.N > 0:
        verifs.append(("Stabilité élastique (N ≤ P_cr)", stable,
                       f"N = {fr(r.N, 1)} kN ; P_cr = {fr(r.Pcr, 1)} kN ; P_cr/N = {fr(r.coef_securite)}"))
    return ModuleRapport(
        cle="flambement", titre=LIBELLES["flambement"],
        resume=f"{r.condition} ; L₀ = {fr(r.L0)} m ; P_cr = {fr(r.Pcr, 1)} kN",
        normes=["Théorie d'Euler — flambement élastique des barres comprimées"],
        hypotheses=[("Conditions d'appui", f"{r.condition} (K = {r.K})"), ("Longueur libre L₀", f"{fr(r.L0)} m"),
                    ("Module d'Young E", f"{fr(r.E, 0)} MPa"), ("Inertie minimale I_min", f"{fr(r.I)} cm⁴"),
                    ("Aire A", f"{fr(r.A)} cm²"), ("Limite élastique f_y", f"{fr(r.fy, 0)} MPa"),
                    ("Effort de compression N", f"{fr(r.N)} kN")],
        resultats=[("Longueur de flambement L_f", f"{fr(r.Lf, 3)} m"),
                   ("Charge critique d'Euler P_cr", f"{fr(r.Pcr, 1)} kN"),
                   ("Contrainte critique σ_cr", f"{fr(r.sigma_cr, 1)} MPa"),
                   ("Rayon de giration i_min", f"{fr(r.i_min)} cm"),
                   ("Élancement λ / λ_E", f"{fr(r.lam, 1)} / {fr(r.lambda_limite, 1)}"),
                   ("Coefficient P_cr / N", fr(r.coef_securite) if r.N > 0 else "—")],
        etapes=etapes, verifications=verifs, remarques=rem,
        figures=[Figure("Figure — Allure du premier mode de flambement", partial(gm.png_mode_flambement,
                                                                                  r.condition), 38),
                 Figure("Figure — Charge critique P_cr en fonction de la longueur libre L₀",
                        partial(gm.png_flambement, Ls, Pcr, r.L0, r.Pcr, r.N), 160)],
    )


# =============================================================================
def rapport_cadres(R: ba.ResultatCadres) -> ModuleRapport:
    D = R.donnees
    bael = D.norme == ba.NORME_BAEL
    normes = ["BAEL 91 révisé 99 (A.5.1)" if bael else "NF EN 1992-1-1 (Eurocode 2) §6.2.3 et §9.2.2"]
    if D.sismique:
        normes.append("RPA 99 version 2003 (art. 7.5.2.2)" if D.regle_sismique == ba.SISMIQUE_RPA
                      else "NF EN 1998-1 (Eurocode 8) DCM §5.4.3.1.2")
    else:
        normes.append("Méthode forfaitaire de Caquot")
    hyp = [("Section b × h", f"{fr(D.b, 0)} × {fr(D.h, 0)} cm"), ("Portée libre L (entre nus)", f"{fr(D.L)} m"),
           ("Béton", f"{'f_c28' if bael else 'f_ck'} = {fr(D.fc28, 0)} MPa"),
           ("Acier", f"{'f_e' if bael else 'f_yk'} = {fr(D.fe, 0)} MPa"),
           ("Effort tranchant ultime V_u", f"{fr(D.Vu, 1)} kN"),
           ("Armatures transversales", f"Ø{D.phi_t} — {D.n_brins} brins — A_t = {fr(R.At, 3)} cm²"),
           ("Ø longitudinal minimal", f"{fr(D.phi_l, 0)} mm"), ("Enrobage", f"{fr(D.enrobage, 1)} cm"),
           ("Zone sismique", D.regle_sismique if D.sismique else "Non")]
    if bael:
        hyp.append(("Fissuration", D.fissuration))
    res = [("Espacement initial S_t0", f"{fr(R.St0, 2)} cm"),
           ("Espacement maximal réglementaire", f"{fr(R.St_max, 2)} cm"),
           ("Nombre total de cadres", f"{R.n_total}"),
           ("Longueur développée d'un ensemble", f"{fr(R.L_dev_cadre, 1)} cm"),
           ("Longueur totale d'acier", f"{fr(R.n_total * R.L_dev_cadre / 100, 2)} m"),
           (f"Masse linéique Ø{D.phi_t}", f"{fr(ba.masse_lineique(D.phi_t), 3)} kg/m"),
           ("Poids total des cadres", f"{fr(R.poids_total, 2)} kg")]
    if bael:
        res.insert(0, ("Contrainte tangente τ_u / τ̄_u", f"{fr(R.tau_u, 3)} / {fr(R.tau_lim, 2)} MPa"))
    else:
        res.insert(0, ("V_Rd,max (cot θ retenu)", f"{fr(R.VRd_max, 1)} kN (cot θ = {fr(R.cot_theta)})"))
    plan = Tableau("Plan de répartition (demi-poutre, de l'appui vers la mi-travée ; répartition symétrique)",
                   ("Zone", "Nombre", "Espacement (cm)", "1er cadre à (cm)"),
                   [(g.zone, g.nombre, fr(g.espacement, 1), fr(g.x_debut, 1)) for g in R.groupes_demi],
                   (70, 28, 41, 41))
    metre = Tableau("Métré des armatures transversales", ("Élément", "Détail"),
                    [(f"Ensemble n° {i}", d) for i, d in enumerate(R.detail_dev, 1)], (40, 140))
    positions = Tableau("Positions des cadres (depuis le nu de l'appui gauche)", ("N°", "x (cm)", "Zone"),
                        [(i + 1, fr(p, 1), z) for i, (p, z) in enumerate(zip(R.positions, R.zones))], (20, 50, 110))
    return ModuleRapport(
        cle="cadres", titre=LIBELLES["cadres"],
        resume=f"{D.b:g}×{D.h:g} cm, L = {fr(D.L)} m : {R.n_total} cadres Ø{D.phi_t}, {fr(R.poids_total, 1)} kg",
        normes=normes, hypotheses=hyp, resultats=res, etapes=R.etapes, verifications=R.verifications,
        tableaux=[plan, metre, positions], remarques=list(R.alertes),
        figures=[Figure("Figure — Coupe transversale (cadre, épingle / cadre intérieur, aciers longitudinaux)",
                        partial(gm.png_coupe, R), 62),
                 Figure("Figure — Plan de ferraillage en élévation : position exacte des cadres",
                        partial(gm.png_ferraillage, R), 178),
                 Figure("Figure — Espacement disposé et espacement requis le long de la poutre",
                        partial(gm.png_espacements, R, ba.espacement_requis), 165)],
    )
