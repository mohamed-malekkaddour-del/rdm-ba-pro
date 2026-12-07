"""
core/ba_armatures.py
====================
Béton armé – Armatures transversales (cadres et étriers) d'une poutre
rectangulaire soumise à l'effort tranchant.

Règlements pris en compte
-------------------------
* BAEL 91 révisé 99  (A.5.1)  – armatures droites (α = 90°), k = 1.
* Eurocode 2 – NF EN 1992-1-1 (§ 6.2.3) – méthode des bielles d'inclinaison
  variable, armatures verticales.
* Option « zone sismique » :
    - RPA 99 version 2003 (art. 7.5.2.2) : zone nodale l' = 2h,
      St ≤ min(h/4 ; 12 Øl) en zone nodale, St ≤ h/2 en zone courante,
      1er cadre à 5 cm au plus du nu de l'appui.
    - Eurocode 8 – DCM (§ 5.4.3.1.2) : l_cr = h_w,
      s ≤ min(h_w/4 ; 24 Øt ; 225 mm ; 8 Øl), 1er cadre à 5 cm au plus.

Répartition hors zone sismique : méthode forfaitaire de CAQUOT
(poutre de section constante, charge uniformément répartie) :
    - 1er cadre à St0/2 du nu de l'appui ;
    - suite de Caquot : 7-8-9-10-11-13-16-20-25-35-40 cm ;
    - chaque espacement est répété n fois, n = nombre de mètres de la
      demi-portée (arrondi à l'entier supérieur) ;
    - on progresse jusqu'à mi-travée, puis répartition symétrique.

Unités d'entrée : b, h, enrobage en cm ; L en m ; fc28, fe en MPa ;
Vu en kN ; diamètres en mm.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

SUITE_CAQUOT = [7, 8, 9, 10, 11, 13, 16, 20, 25, 35, 40]   # cm
GAMMA_B = 1.5
GAMMA_S = 1.15
RHO_ACIER = 7850.0        # kg/m³

NORME_BAEL = "BAEL 91 révisé 99"
NORME_EC2 = "Eurocode 2"
FISSURATION = {
    "Peu préjudiciable": (0.20, 5.0),
    "Préjudiciable": (0.15, 4.0),
    "Très préjudiciable": (0.15, 4.0),
}
SISMIQUE_RPA = "RPA 99 v2003"
SISMIQUE_EC8 = "Eurocode 8 (DCM)"


def masse_lineique(phi_mm: float) -> float:
    """Masse linéique d'une barre (kg/m) : 0.006165·Ø² (Ø en mm)."""
    return math.pi * (phi_mm / 1000) ** 2 / 4 * RHO_ACIER


@dataclass
class DonneesCadres:
    b: float = 30.0                 # cm
    h: float = 50.0                 # cm
    L: float = 5.0                  # m (portée libre entre nus d'appuis)
    fc28: float = 25.0              # MPa (fck pour l'EC2)
    fe: float = 400.0               # MPa (fyk pour l'EC2)
    phi_t: int = 8                  # mm
    n_brins: int = 2
    Vu: float = 150.0               # kN
    phi_l: float = 14.0             # mm (plus petit Ø longitudinal)
    enrobage: float = 2.5           # cm
    norme: str = NORME_BAEL
    fissuration: str = "Peu préjudiciable"
    sismique: bool = False
    regle_sismique: str = SISMIQUE_RPA


@dataclass
class Groupe:
    """Groupe de cadres de même espacement (pour le plan de répartition)."""
    zone: str
    nombre: int
    espacement: float          # cm
    x_debut: float             # cm, position du 1er cadre du groupe (depuis le nu gauche)


@dataclass
class ResultatCadres:
    donnees: DonneesCadres
    d: float = 0.0                       # cm
    At: float = 0.0                      # cm²
    tau_u: float = 0.0                   # MPa (BAEL) ; contrainte de cisaillement
    tau_lim: float = 0.0                 # MPa
    ft28: float = 0.0
    St_calc: float = 0.0                 # cm, espacement issu de l'effort tranchant
    St_max: float = 0.0                  # cm, espacement maximal réglementaire
    St_min_pct: float = 0.0              # cm, issu du pourcentage minimal
    St0: float = 0.0                     # cm, espacement initial retenu
    VRd_max: float = 0.0                 # kN (EC2)
    cot_theta: float = 0.0               # (EC2)
    s_critique: float | None = None      # cm (sismique)
    s_courant: float | None = None       # cm (sismique)
    l_critique: float | None = None      # cm (sismique)
    positions: list = field(default_factory=list)   # cm depuis le nu gauche
    zones: list = field(default_factory=list)       # "critique" | "courante" pour chaque cadre
    groupes_demi: list = field(default_factory=list)  # Groupe pour la demi-poutre gauche
    n_total: int = 0
    L_dev_cadre: float = 0.0             # cm, longueur développée d'un ensemble (cadre + épingle…)
    detail_dev: list = field(default_factory=list)
    poids_total: float = 0.0             # kg
    verifications: list = field(default_factory=list)  # (libellé, ok: bool, détail)
    etapes: list = field(default_factory=list)          # LaTeX
    alertes: list = field(default_factory=list)

    @property
    def beton_ok(self) -> bool:
        if self.donnees.norme == NORME_BAEL:
            return self.tau_u <= self.tau_lim
        return self.VRd_max >= self.donnees.Vu


# =============================================================================
#  Espacement requis par l'effort tranchant
# =============================================================================
def _St_requis_BAEL(D: DonneesCadres, V_kN: float, At: float, d: float, ft28: float) -> float:
    """Espacement (cm) requis pour reprendre V (BAEL A.5.1.23, k = 1, α = 90°)."""
    tau = V_kN * 10 / (D.b * d)                          # kN/cm² -> MPa : ×10
    excedent = tau - 0.3 * ft28 * 1.0
    if excedent <= 0:
        return float("inf")
    # At/(b0·St) ≥ γs·(τu − 0.3·ft28·k) / (0.9·fe)
    return 0.9 * At * D.fe / (GAMMA_S * D.b * excedent)


def _St_requis_EC2(D: DonneesCadres, V_kN: float, At: float, d: float, cot: float) -> float:
    """Espacement (cm) requis par l'EC2 : s ≤ Asw·z·fywd·cotθ / VEd."""
    if V_kN <= 0:
        return float("inf")
    z = 0.9 * d                                          # cm
    fywd = D.fe / GAMMA_S                                # MPa
    return At * z * fywd * cot / (V_kN * 10)             # (cm²·cm·MPa)/(kN·10) -> cm


def espacement_requis(res: ResultatCadres, x_cm: float) -> float:
    """Espacement requis (cm) à l'abscisse x (cm depuis le nu gauche),
    en supposant une charge uniforme : V(x) = Vu·(1 − 2x/L) (symétrique)."""
    D = res.donnees
    L = D.L * 100
    xs = min(x_cm, L - x_cm)
    V = D.Vu * max(0.0, 1 - 2 * xs / L)
    if D.norme == NORME_BAEL:
        s = _St_requis_BAEL(D, V, res.At, res.d, res.ft28)
    else:
        s = _St_requis_EC2(D, V, res.At, res.d, res.cot_theta)
    return min(s, res.St_max, res.St_min_pct)


# =============================================================================
#  Calcul principal
# =============================================================================
def calculer_cadres(D: DonneesCadres) -> ResultatCadres:
    R = ResultatCadres(donnees=D)
    E = R.etapes
    if min(D.b, D.h, D.L, D.fc28, D.fe, D.Vu) <= 0:
        raise ValueError("Toutes les données doivent être strictement positives.")
    if 2 * D.enrobage + 2 * D.phi_t / 10 >= min(D.b, D.h):
        raise ValueError("Enrobage trop important vis-à-vis des dimensions de la section.")

    R.d = 0.9 * D.h
    R.At = D.n_brins * math.pi * (D.phi_t / 10) ** 2 / 4
    E.append(r"\textbf{1. Données géométriques}")
    E.append(rf"d=0{{,}}9\,h=0{{,}}9\times{D.h:.1f}={R.d:.1f}\ \text{{cm}}")
    E.append(rf"A_t=n\cdot\dfrac{{\pi\,\varnothing_t^2}}{{4}}={D.n_brins}\times\dfrac{{\pi\times{D.phi_t / 10:.1f}^2}}{{4}}"
             rf"={R.At:.3f}\ \text{{cm}}^2")

    # ------------------------------------------------------------------ BAEL
    if D.norme == NORME_BAEL:
        R.ft28 = 0.6 + 0.06 * D.fc28
        R.tau_u = D.Vu * 10 / (D.b * R.d)
        k_lim, plafond = FISSURATION[D.fissuration]
        R.tau_lim = min(k_lim * D.fc28 / GAMMA_B, plafond)
        E.append(r"\textbf{2. Contrainte tangente conventionnelle (BAEL A.5.1.1)}")
        E.append(rf"\tau_u=\dfrac{{V_u}}{{b_0\,d}}=\dfrac{{{D.Vu:.1f}\times10^3}}{{{D.b * 10:.0f}\times{R.d * 10:.0f}}}"
                 rf"={R.tau_u:.3f}\ \text{{MPa}}")
        E.append(rf"\bar\tau_u=\min\left({k_lim:.2f}\,\dfrac{{f_{{c28}}}}{{\gamma_b}}\,;\,{plafond:.0f}\ \text{{MPa}}\right)"
                 rf"={R.tau_lim:.3f}\ \text{{MPa}}\quad({D.fissuration.lower()})")
        R.verifications.append(("Contrainte tangente τu ≤ τ̄u", R.tau_u <= R.tau_lim,
                                f"τu = {R.tau_u:.3f} MPa ; τ̄u = {R.tau_lim:.3f} MPa"))

        E.append(r"\textbf{3. Espacement initial (BAEL A.5.1.23, } k=1,\ \alpha=90^\circ)")
        E.append(rf"f_{{t28}}=0{{,}}6+0{{,}}06\,f_{{c28}}={R.ft28:.2f}\ \text{{MPa}}")
        R.St_calc = _St_requis_BAEL(D, D.Vu, R.At, R.d, R.ft28)
        E.append(r"\dfrac{A_t}{b_0\,S_t}\ge\dfrac{\gamma_s\,(\tau_u-0{,}3\,f_{t28}\,k)}{0{,}9\,f_e}"
                 r"\;\Rightarrow\;S_{t}\le\dfrac{0{,}9\,A_t\,f_e}{\gamma_s\,b_0\,(\tau_u-0{,}3\,f_{t28})}")
        if math.isinf(R.St_calc):
            E.append(r"\tau_u\le0{,}3\,f_{t28}\Rightarrow \text{armatures minimales seules}")
        else:
            E.append(rf"S_t\le\dfrac{{0{{,}}9\times{R.At:.3f}\times{D.fe:.0f}}}{{1{{,}}15\times{D.b:.1f}\times"
                     rf"({R.tau_u:.3f}-0{{,}}3\times{R.ft28:.2f})}}={R.St_calc:.2f}\ \text{{cm}}")
        # Espacement maximal et pourcentage minimal
        R.St_max = min(0.9 * R.d, 40.0)
        R.St_min_pct = R.At * D.fe / (0.4 * D.b)
        E.append(r"\textbf{4. Conditions réglementaires (BAEL A.5.1.22)}")
        E.append(rf"S_{{t}}\le\min(0{{,}}9\,d\,;\,40\ \text{{cm}})={R.St_max:.2f}\ \text{{cm}}")
        E.append(rf"\dfrac{{A_t\,f_e}}{{b_0\,S_t}}\ge0{{,}}4\ \text{{MPa}}\Rightarrow S_t\le"
                 rf"\dfrac{{{R.At:.3f}\times{D.fe:.0f}}}{{0{{,}}4\times{D.b:.1f}}}={R.St_min_pct:.2f}\ \text{{cm}}")
        phi_max = min(D.h * 10 / 35, D.phi_l, D.b * 10 / 10)
        R.verifications.append(("Diamètre Øt ≤ min(h/35 ; Øl ; b/10)", D.phi_t <= phi_max + 1e-9,
                                f"Øt = {D.phi_t} mm ; limite = {phi_max:.1f} mm"))
    # ------------------------------------------------------------------- EC2
    else:
        fck, fyk = D.fc28, D.fe
        fcd = fck / GAMMA_B
        z = 0.9 * R.d
        nu1 = 0.6 * (1 - fck / 250)
        E.append(r"\textbf{2. Résistance des bielles (EC2 §6.2.3, } \alpha=90^\circ)")
        E.append(rf"z=0{{,}}9\,d={z:.1f}\ \text{{cm}}\quad \nu_1=0{{,}}6\left(1-\dfrac{{f_{{ck}}}}{{250}}\right)={nu1:.3f}"
                 rf"\quad f_{{cd}}={fcd:.2f}\ \text{{MPa}}")

        def vrdmax(cot):
            return D.b * z * nu1 * fcd / (cot + 1 / cot) / 10   # kN

        cot = 2.5
        while cot > 1.0 and vrdmax(cot) < D.Vu:
            cot = round(cot - 0.01, 2)
        R.cot_theta = cot
        R.VRd_max = vrdmax(cot)
        E.append(rf"V_{{Rd,max}}=\dfrac{{b_w\,z\,\nu_1\,f_{{cd}}}}{{\cot\theta+\tan\theta}}={R.VRd_max:.1f}\ \text{{kN}}"
                 rf"\quad(\cot\theta={cot:.2f})")
        R.verifications.append(("Bielles : VEd ≤ VRd,max", R.VRd_max >= D.Vu,
                                f"VEd = {D.Vu:.1f} kN ; VRd,max = {R.VRd_max:.1f} kN (cotθ = {cot:.2f})"))
        k = min(1 + math.sqrt(200 / (R.d * 10)), 2.0)
        vmin = 0.035 * k ** 1.5 * math.sqrt(fck)
        VRdc_min = vmin * D.b * R.d / 10
        E.append(rf"V_{{Rd,c}}\ge v_{{min}}\,b_w\,d=0{{,}}035\,k^{{3/2}}\sqrt{{f_{{ck}}}}\,b_w\,d={VRdc_min:.1f}\ \text{{kN}}"
                 r"\ \text{(info.)}")
        E.append(r"\textbf{3. Espacement initial (EC2 éq. 6.8)}")
        R.St_calc = _St_requis_EC2(D, D.Vu, R.At, R.d, cot)
        E.append(rf"s\le\dfrac{{A_{{sw}}\,z\,f_{{ywd}}\cot\theta}}{{V_{{Ed}}}}=\dfrac{{{R.At:.3f}\times{z:.1f}\times"
                 rf"{fyk / GAMMA_S:.1f}\times{cot:.2f}}}{{{D.Vu:.1f}\times10}}={R.St_calc:.2f}\ \text{{cm}}")
        rho_min = 0.08 * math.sqrt(fck) / fyk
        R.St_max = min(0.75 * R.d, 60.0)
        R.St_min_pct = R.At / (rho_min * D.b)
        E.append(r"\textbf{4. Dispositions constructives (EC2 §9.2.2)}")
        E.append(rf"s_{{l,max}}=0{{,}}75\,d={0.75 * R.d:.2f}\ \text{{cm}}")
        E.append(rf"\rho_{{w,min}}=\dfrac{{0{{,}}08\sqrt{{f_{{ck}}}}}}{{f_{{yk}}}}={rho_min * 100:.3f}\,\%"
                 rf"\Rightarrow s\le\dfrac{{A_{{sw}}}}{{\rho_{{w,min}}\,b_w}}={R.St_min_pct:.2f}\ \text{{cm}}")

    R.St0 = min(R.St_calc, R.St_max, R.St_min_pct)
    E.append(rf"\Rightarrow\ S_{{t0}}=\min(S_t\,;\,S_{{t,max}}\,;\,S_{{t,\%min}})={R.St0:.2f}\ \text{{cm}}")
    R.verifications.append(("Espacement maximal réglementaire", R.St0 <= R.St_max + 1e-9,
                            f"St0 = {R.St0:.2f} cm ≤ {R.St_max:.2f} cm"))
    R.verifications.append(("Pourcentage minimal d'armatures", R.St0 <= R.St_min_pct + 1e-9,
                            f"St0 = {R.St0:.2f} cm ≤ {R.St_min_pct:.2f} cm"))
    ok_min = R.St0 >= 7.0
    R.verifications.append(("Espacement minimal pratique (≥ 7 cm)", ok_min,
                            f"St0 = {R.St0:.2f} cm"))
    if not ok_min:
        R.alertes.append("L'espacement initial est inférieur à 7 cm : augmentez le diamètre des cadres, "
                         "le nombre de brins ou la section du béton.")
    if not R.beton_ok:
        R.alertes.append("La résistance du béton au cisaillement est dépassée : redimensionnez la section "
                         "(augmenter b ou h) ou la classe de béton.")

    # ------------------------------------------------------ répartition
    if D.sismique:
        _repartition_sismique(R)
    else:
        _repartition_caquot(R)

    # Vérification de la répartition vis-à-vis de l'effort tranchant (V linéaire)
    ecart_ok = True
    pos = R.positions
    for i in range(1, len(pos)):
        s = pos[i] - pos[i - 1]
        # on compare à l'espacement requis côté appui (le plus défavorable)
        if s > espacement_requis(R, min(pos[i - 1], D.L * 100 - pos[i])) * 1.001 + 0.05:
            ecart_ok = False
            break
    R.verifications.append(("Répartition compatible avec V(x) (charge uniforme)", ecart_ok,
                            "Espacements disposés ≤ espacements requis le long de la poutre"))

    _metre(R)
    return R


# =============================================================================
#  Répartition de Caquot (hors zone sismique)
# =============================================================================
def _repartition_caquot(R: ResultatCadres) -> None:
    D = R.donnees
    L = D.L * 100                         # cm
    demi = L / 2
    n_rep = max(1, math.ceil(D.L / 2 - 1e-9))   # nombre de mètres de la demi-portée
    St0 = R.St0
    s_cap = math.floor(min(R.St_max, R.St_min_pct))   # cm (entier, côté sécurité)

    # Suite effective : on démarre à la plus grande valeur de la suite ≤ St0
    candidats = [s for s in SUITE_CAQUOT if s <= St0 + 1e-9]
    if candidats:
        depart = candidats[-1]
        suite = [s for s in SUITE_CAQUOT if s >= depart]
    else:
        depart = max(5, math.floor(St0))
        suite = [depart] + SUITE_CAQUOT
    suite = [min(s, s_cap) for s in suite]
    # supprime les doublons consécutifs issus du plafonnement
    suite_eff = []
    for s in suite:
        if not suite_eff or s != suite_eff[-1]:
            suite_eff.append(s)

    E = R.etapes
    E.append(r"\textbf{5. Répartition – méthode de Caquot}")
    E.append(rf"n=\left\lceil \dfrac{{L}}{{2}}\right\rceil=\left\lceil{D.L / 2:.2f}\right\rceil={n_rep}"
             r"\ \text{répétitions par espacement}")
    E.append(rf"\text{{1}}^{{\text{{er}}}}\text{{ cadre à }}S_{{t0}}/2={depart / 2:.1f}\ \text{{cm du nu de l'appui}}")
    E.append(r"\text{Suite : }" + r"\to".join(str(s) for s in suite_eff) + r"\ \text{cm (plafonnée à } "
             + f"{s_cap}" + r"\ \text{cm)}")

    x = depart / 2
    gauche = [x]
    groupes = [Groupe("1er cadre (à St0/2 du nu)", 1, depart / 2, x)]
    idx = 0
    while True:
        s = suite_eff[min(idx, len(suite_eff) - 1)]
        dernier = idx >= len(suite_eff) - 1
        n_place = 0
        x_deb = x + s
        reps = n_rep if not dernier else 10 ** 6
        for _ in range(reps):
            if x + s > demi + 1e-9:
                break
            x += s
            gauche.append(x)
            n_place += 1
        if n_place:
            groupes.append(Groupe("Caquot", n_place, s, x_deb))
        if x + s > demi + 1e-9 or dernier:
            break
        idx += 1

    # Symétrie
    droite = [L - p for p in reversed(gauche)]
    gap = droite[0] - gauche[-1]
    positions = list(gauche)
    if gap < 0.5 * suite_eff[0]:           # deux cadres quasi confondus au milieu
        positions[-1] = demi
        positions += droite[1:]
    else:
        if gap > s_cap + 1e-9:             # on ajoute un cadre au milieu
            positions.append(demi)
        positions += droite
    R.positions = positions
    R.zones = ["courante"] * len(positions)
    R.groupes_demi = groupes
    R.n_total = len(positions)


# =============================================================================
#  Répartition en zone sismique
# =============================================================================
def _repartition_sismique(R: ResultatCadres) -> None:
    D = R.donnees
    L = D.L * 100
    E = R.etapes
    x1 = 5.0                                   # 1er cadre à 5 cm du nu
    if D.regle_sismique == SISMIQUE_RPA:
        lc = 2 * D.h
        s_regl_c = min(D.h / 4, 12 * D.phi_l / 10)
        s_regl_cour = D.h / 2
        E.append(r"\textbf{5. Dispositions parasismiques (RPA 99 v2003, art. 7.5.2.2)}")
        E.append(rf"l'=2\,h={lc:.1f}\ \text{{cm}}\quad;\quad S_{{t,nodale}}\le\min\left(\dfrac{{h}}{{4}}\,;\,12\,\varnothing_l\right)"
                 rf"={s_regl_c:.2f}\ \text{{cm}}\quad;\quad S_{{t,courante}}\le\dfrac{{h}}{{2}}={s_regl_cour:.1f}\ \text{{cm}}")
    else:
        lc = D.h
        s_regl_c = min(D.h / 4, 24 * D.phi_t / 10, 22.5, 8 * D.phi_l / 10)
        s_regl_cour = R.St_max
        E.append(r"\textbf{5. Dispositions parasismiques (EC8 DCM, §5.4.3.1.2)}")
        E.append(rf"l_{{cr}}=h_w={lc:.1f}\ \text{{cm}}\quad;\quad s\le\min\left(\dfrac{{h_w}}{{4}}\,;\,24\,\varnothing_t\,;\,"
                 rf"22{{,}}5\ \text{{cm}}\,;\,8\,\varnothing_l\right)={s_regl_c:.2f}\ \text{{cm}}")
        if D.phi_t < 6:
            R.verifications.append(("EC8 : Øt ≥ 6 mm", False, f"Øt = {D.phi_t} mm"))
    lc = min(lc, L / 2)
    s_c = math.floor(min(s_regl_c, R.St0) * 2) / 2          # arrondi inf. au 0,5 cm
    s_c = max(s_c, 5.0)
    # zone courante : espacement requis au bout de la zone critique
    s_req_fin = espacement_requis(R, lc)
    s_cour_max = math.floor(min(s_regl_cour, s_req_fin, R.St_max, R.St_min_pct))
    s_cour_max = max(s_cour_max, s_c)
    R.s_critique, R.l_critique = s_c, lc
    E.append(rf"S_{{t,crit}}=\min(S_{{t,regl}}\,;\,S_{{t0}})\Rightarrow {s_c:.1f}\ \text{{cm}}"
             rf"\qquad S_{{t,cour}}\le\min(S_{{t,regl}}\,;\,S_t(x=l_c)\,;\,S_{{t,max}})={s_cour_max:.0f}\ \text{{cm}}")
    R.verifications.append(("Espacement en zone critique", s_c <= s_regl_c + 1e-9,
                            f"s = {s_c:.1f} cm ≤ {s_regl_c:.2f} cm"))

    # Zone critique gauche
    gauche = []
    x = x1
    while x <= lc + 1e-9:
        gauche.append(x)
        x += s_c
    n_c = len(gauche)
    # Zone courante
    x_a = gauche[-1]
    x_b = L - x_a
    L_cour = x_b - x_a
    n_esp = max(1, math.ceil(L_cour / s_cour_max - 1e-9))
    s_reel = L_cour / n_esp
    R.s_courant = s_reel
    milieu = [x_a + k * s_reel for k in range(1, n_esp)]
    droite = [L - p for p in reversed(gauche)]
    R.positions = gauche + milieu + droite
    R.zones = ["critique"] * n_c + ["courante"] * len(milieu) + ["critique"] * n_c
    R.n_total = len(R.positions)
    R.groupes_demi = [
        Groupe("Zone critique", n_c, s_c, x1),
        Groupe("Zone courante (totale)", len(milieu), s_reel, x_a + s_reel),
    ]
    E.append(rf"\text{{Zone critique : }}{n_c}\text{{ cadres}}/\text{{extrémité}}\ ;\ "
             rf"\text{{zone courante : }}{len(milieu)}\text{{ cadres à }}{s_reel:.1f}\ \text{{cm}}")


# =============================================================================
#  Métré
# =============================================================================
def _metre(R: ResultatCadres) -> None:
    D = R.donnees
    phi = D.phi_t / 10                               # cm
    b_ax = D.b - 2 * D.enrobage - phi                # dimensions à l'axe du cadre
    h_ax = D.h - 2 * D.enrobage - phi
    l_cr = max(10 * phi, 7.0) if D.sismique else max(5 * phi, 5.0)   # crochet à 135°
    L_cadre = 2 * (b_ax + h_ax) + 2 * l_cr
    detail = [f"Cadre extérieur : 2×({b_ax:.1f} + {h_ax:.1f}) + 2×{l_cr:.1f} (crochets 135°) = {L_cadre:.1f} cm"]
    total = L_cadre
    if D.n_brins == 3:
        L_ep = h_ax + 2 * l_cr
        detail.append(f"Épingle : {h_ax:.1f} + 2×{l_cr:.1f} = {L_ep:.1f} cm")
        total += L_ep
    elif D.n_brins == 4:
        L_int = 2 * (b_ax / 3 + h_ax) + 2 * l_cr
        detail.append(f"Cadre intérieur : 2×({b_ax / 3:.1f} + {h_ax:.1f}) + 2×{l_cr:.1f} = {L_int:.1f} cm")
        total += L_int
    R.L_dev_cadre = total
    R.detail_dev = detail
    ml = masse_lineique(D.phi_t)
    R.poids_total = R.n_total * total / 100 * ml
    R.etapes.append(r"\textbf{6. Métré}")
    R.etapes.append(rf"L_{{dév}}={total:.1f}\ \text{{cm}}\quad;\quad m=\dfrac{{\pi\,\varnothing^2}}{{4}}\,\rho"
                    rf"={ml:.3f}\ \text{{kg/m}}")
    R.etapes.append(rf"P={R.n_total}\times{total / 100:.3f}\times{ml:.3f}={R.poids_total:.2f}\ \text{{kg}}")
