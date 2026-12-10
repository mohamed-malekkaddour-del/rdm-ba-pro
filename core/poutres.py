"""
core/poutres.py
===============
Analyse statique de poutres droites sur un nombre quelconque d'appuis :

    * appui simple   (rouleau)      : bloque le déplacement vertical ;
    * articulation   (rotule fixe)  : bloque les déplacements vertical et horizontal ;
    * encastrement                  : bloque les deux déplacements et la rotation.

Les poutres peuvent être isostatiques (deux appuis, console…) ou
hyperstatiques (poutre continue, bi-encastrée, encastrée–appuyée…), avec
éventuellement des porte-à-faux.

Chargements : forces ponctuelles P (kN) et charges réparties q (kN/m) sur
un tronçon [x1, x2].

Convention de signes (convention « génie civil ») :
    * Charges positives vers le bas ; réactions positives vers le haut.
    * V(x) : effort tranchant à gauche de la section,  V = dM/dx.
    * M(x) > 0 : moment fléchissant positif = fibre inférieure tendue.
    * Flèche f(x) > 0 vers le bas.

Méthode :
    1. Réactions d'appui par la méthode des déplacements (méthode de rigidité,
       éléments finis de poutre d'Euler-Bernoulli). Elle s'applique aux cas
       isostatiques comme hyperstatiques et donne des résultats exacts aux
       nœuds pour des charges ponctuelles et uniformes.
    2. V(x) et M(x) exacts, par tronçons (polynômes de degré 1 et 2), obtenus
       par la méthode des coupures une fois les réactions connues.
    3. Déformée : déplacements nodaux du même calcul (EI·f'' = −M).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from numpy.polynomial import Polynomial as Poly

APPUI_SIMPLE = "Appui simple"
ARTICULATION = "Articulation"
ENCASTREMENT = "Encastrement"
TYPES_APPUI = [APPUI_SIMPLE, ARTICULATION, ENCASTREMENT]
# réactions : (verticale, horizontale, moment)
_BLOCAGES = {APPUI_SIMPLE: 1, ARTICULATION: 2, ENCASTREMENT: 3}
_FORCE = {APPUI_SIMPLE: 1, ARTICULATION: 2, ENCASTREMENT: 3}

N_ELEMENTS = 480          # finesse du maillage (le calcul reste exact aux nœuds)


@dataclass
class Appui:
    x: float               # m, position depuis l'extrémité gauche
    type: str = APPUI_SIMPLE
    nom: str = ""          # A, B, C… (attribué par ordre de position)


@dataclass
class ChargePonctuelle:
    P: float   # kN (positif vers le bas)
    a: float   # m, position depuis l'extrémité gauche


@dataclass
class ChargeRepartie:
    q: float   # kN/m (positif vers le bas)
    x1: float  # m
    x2: float  # m

    @property
    def resultante(self) -> float:
        return self.q * (self.x2 - self.x1)

    @property
    def xc(self) -> float:
        return (self.x1 + self.x2) / 2


@dataclass
class Reaction:
    appui: Appui
    R: float               # kN, positive vers le haut
    M: float = 0.0         # kN·m, moment d'encastrement (même signe que M(x) au droit de l'appui)


@dataclass
class ResultatPoutre:
    appuis: list[Appui]
    L: float
    EI: float                        # kN·m²
    x: np.ndarray
    V: np.ndarray                    # kN
    M: np.ndarray                    # kN·m
    f: np.ndarray                    # mm (positif vers le bas)
    reactions: list[Reaction]
    h: int                           # degré d'hyperstaticité
    troncons: list = field(default_factory=list)     # [(x0, x1, polyV, polyM)]
    etapes: list = field(default_factory=list)       # étapes LaTeX
    alertes: list = field(default_factory=list)

    # --- description ----------------------------------------------------------
    @property
    def description(self) -> str:
        return " ; ".join(f"{a.nom} : {a.type.lower()} (x = {a.x:g} m)" for a in self.appuis)

    @property
    def nature(self) -> str:
        if self.h == 0:
            return "isostatique"
        if self.h > 0:
            return f"hyperstatique de degré {self.h}"
        return "instable horizontalement (sans effet sous charges verticales)"

    # --- extrema --------------------------------------------------------------
    @property
    def V_max(self) -> float:
        return float(np.max(np.abs(self.V)))

    @property
    def M_max(self) -> float:
        i = int(np.argmax(np.abs(self.M)))
        return float(self.M[i])

    @property
    def x_M_max(self) -> float:
        return float(self.x[int(np.argmax(np.abs(self.M)))])

    @property
    def M_pos(self) -> float:
        """Moment positif maximal (en travée, fibre inférieure tendue)."""
        v = float(max(self.M.max(), 0.0))
        return 0.0 if abs(v) < 1e-6 else v

    @property
    def M_neg(self) -> float:
        """Moment négatif maximal (sur appuis, fibre supérieure tendue)."""
        v = float(min(self.M.min(), 0.0))
        return 0.0 if abs(v) < 1e-6 else v

    @property
    def f_max(self) -> float:
        i = int(np.argmax(np.abs(self.f)))
        return float(self.f[i])

    @property
    def x_f_max(self) -> float:
        return float(self.x[int(np.argmax(np.abs(self.f)))])


# -----------------------------------------------------------------------------
def _fmt_poly(p: Poly, var: str = "x") -> str:
    """Écrit un polynôme (coefficients croissants) en LaTeX lisible."""
    c = [0.0 if abs(v) < 1e-9 else float(v) for v in p.coef]
    termes = []
    for deg, coef in enumerate(c):
        if coef == 0:
            continue
        val = f"{abs(coef):.3f}".rstrip("0").rstrip(".")
        if deg == 0:
            t = val
        elif deg == 1:
            t = f"{val}\\,{var}"
        else:
            t = f"{val}\\,{var}^{deg}"
        termes.append(("-" if coef < 0 else "+", t))
    if not termes:
        return "0"
    s = ("-" if termes[0][0] == "-" else "") + termes[0][1]
    for sg, t in termes[1:]:
        s += f" {sg} {t}"
    return s


def preparer_appuis(appuis: list[Appui], L: float) -> tuple[list[Appui], list[str]]:
    """Trie les appuis, fusionne ceux placés au même endroit (le plus rigide l'emporte),
    nomme A, B, C… et contrôle la stabilité. Lève ValueError si la poutre est un mécanisme."""
    alertes = []
    if any(a.x < -1e-9 or a.x > L + 1e-9 for a in appuis):
        raise ValueError("Un appui est placé hors de la poutre (0 ≤ x ≤ L).")
    par_x: dict[float, Appui] = {}
    for a in appuis:
        k = round(min(max(a.x, 0.0), L), 6)
        if k in par_x:
            alertes.append(f"Deux appuis à x = {k:g} m : seul le plus rigide est conservé.")
            if _BLOCAGES[a.type] > _BLOCAGES[par_x[k].type]:
                par_x[k] = Appui(k, a.type)
        else:
            par_x[k] = Appui(k, a.type)
    res = [par_x[k] for k in sorted(par_x)]
    for i, a in enumerate(res):
        a.nom = chr(ord("A") + i) if i < 26 else f"A{i}"
    if not res:
        raise ValueError("Ajoutez au moins un appui.")
    if len(res) == 1 and res[0].type != ENCASTREMENT:
        raise ValueError("Poutre instable (mécanisme) : un seul appui ne suffit que s'il s'agit d'un "
                         "encastrement. Ajoutez un deuxième appui ou choisissez « Encastrement ».")
    if not any(a.type in (ARTICULATION, ENCASTREMENT) for a in res):
        alertes.append("Aucune articulation ni encastrement : la poutre peut glisser horizontalement. "
                       "Sans effet sous charges verticales, mais remplacez un appui simple par une articulation "
                       "pour un système stable.")
    return res, alertes


def degre_hyperstaticite(appuis: list[Appui]) -> tuple[int, int]:
    """(r, h) : nombre d'inconnues de liaison et degré d'hyperstaticité h = r − 3."""
    r = sum(_FORCE[a.type] for a in appuis)
    return r, r - 3


# -----------------------------------------------------------------------------
def _resoudre_rigidite(L, EI, appuis, pts, rep):
    """Méthode des déplacements (éléments de poutre d'Euler-Bernoulli à 2 nœuds,
    ddl : flèche w (vers le bas) et rotation θ = dw/dx).
    Renvoie (nœuds, w [m], réactions verticales [kN, vers le haut], moments d'encastrement)."""
    cles = [0.0, L] + [a.x for a in appuis] + [c.a for c in pts] + [v for c in rep for v in (c.x1, c.x2)]
    noeuds = np.unique(np.round(np.concatenate([np.linspace(0, L, N_ELEMENTS + 1), cles]), 9))
    n = len(noeuds)
    K = np.zeros((2 * n, 2 * n))
    F = np.zeros(2 * n)
    for e in range(n - 1):
        l = noeuds[e + 1] - noeuds[e]
        k = EI / l ** 3 * np.array([[12, 6 * l, -12, 6 * l],
                                    [6 * l, 4 * l * l, -6 * l, 2 * l * l],
                                    [-12, -6 * l, 12, -6 * l],
                                    [6 * l, 2 * l * l, -6 * l, 4 * l * l]])
        d = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        K[np.ix_(d, d)] += k
        xm = 0.5 * (noeuds[e] + noeuds[e + 1])
        q = sum(c.q for c in rep if c.x1 <= xm <= c.x2)
        if q:
            F[d] += q * np.array([l / 2, l * l / 12, l / 2, -l * l / 12])
    for c in pts:
        F[2 * int(np.argmin(np.abs(noeuds - c.a)))] += c.P
    bloques = []
    ind = {}
    for a in appuis:
        i = int(np.argmin(np.abs(noeuds - a.x)))
        ind[a.nom] = i
        bloques.append(2 * i)
        if a.type == ENCASTREMENT:
            bloques.append(2 * i + 1)
    libres = np.setdiff1d(np.arange(2 * n), bloques)
    u = np.zeros(2 * n)
    u[libres] = np.linalg.solve(K[np.ix_(libres, libres)], F[libres])
    r = K @ u - F                                   # efforts exercés par les appuis (sens de w et θ)
    R = {a.nom: float(-r[2 * ind[a.nom]]) for a in appuis}                    # vers le haut
    # moment d'encastrement exprimé comme la valeur de M(x) au droit de l'appui
    Mz = {a.nom: (float(r[2 * ind[a.nom] + 1]) if a.type == ENCASTREMENT else 0.0) for a in appuis}
    return noeuds, u[0::2], R, Mz


def analyser_poutre(appuis: list[Appui], L: float, EI: float,
                    ponctuelles: list[ChargePonctuelle],
                    reparties: list[ChargeRepartie]) -> ResultatPoutre:
    """Analyse complète d'une poutre droite sur appuis quelconques."""
    if L <= 0:
        raise ValueError("La portée L doit être strictement positive.")
    if EI <= 0:
        raise ValueError("La rigidité EI doit être strictement positive.")
    appuis, alertes = preparer_appuis(appuis, L)

    pts = [c for c in ponctuelles if abs(c.P) > 0 and 0 <= c.a <= L]
    rep = []
    for c in reparties:
        x1, x2 = sorted((max(0.0, c.x1), min(L, c.x2)))
        if abs(c.q) > 0 and x2 > x1:
            rep.append(ChargeRepartie(c.q, x1, x2))

    r, h = degre_hyperstaticite(appuis)
    noeuds, w, R, Mz = _resoudre_rigidite(L, EI, appuis, pts, rep)
    # Mz = couple exercé par l'appui = saut de M(x) en traversant l'appui (de gauche à droite).
    # Valeur affichée : moment dans la poutre au droit de l'appui (côté poutre pour une extrémité droite).
    reactions = [Reaction(a, R[a.nom], -Mz[a.nom] if a.x >= L - 1e-9 else Mz[a.nom]) for a in appuis]

    F_tot = sum(c.P for c in pts) + sum(c.resultante for c in rep)
    etapes: list[str] = []
    # ---------------------------------------------------------- 1. système
    etapes.append(r"\textbf{1. Système statique et degré d'hyperstaticité}")
    detail = r"\ +\ ".join(f"{_FORCE[a.type]}\\,({a.nom})" for a in appuis)
    etapes.append(rf"r={detail}={r}\ \text{{inconnues de liaison}}\qquad h=r-3={h}")
    if h == 0:
        etapes.append(r"h=0\ :\ \text{poutre isostatique, les 3 équations de la statique suffisent}")
    elif h > 0:
        etapes.append(rf"h={h}>0\ :\ \text{{poutre hyperstatique : il faut {h} équation(s) de déformation en plus}}")
    else:
        etapes.append(r"h<0\ :\ \text{liaison horizontale manquante (sans effet sous charges verticales)}")

    # ---------------------------------------------------------- 2. réactions
    etapes.append(r"\textbf{2. Réactions d'appui}")
    if h <= 0 and len(appuis) == 2 and not any(a.type == ENCASTREMENT for a in appuis):
        a, b = appuis
        Mo = sum(c.P * (c.a - a.x) for c in pts) + sum(c.resultante * (c.xc - a.x) for c in rep)
        etapes.append(rf"\sum M_{{/{a.nom}}}=0\;\Rightarrow\;R_{b.nom}\,({b.x:g}-{a.x:g})-\sum F_i\,(x_i-{a.x:g})=0")
        etapes.append(rf"R_{b.nom}=\dfrac{{{Mo:.3f}}}{{{b.x - a.x:.3f}}}={R[b.nom]:.3f}\ \text{{kN}}")
        etapes.append(rf"\sum F_y=0\;\Rightarrow\;R_{a.nom}={F_tot:.3f}-{R[b.nom]:.3f}={R[a.nom]:.3f}\ \text{{kN}}")
    elif len(appuis) == 1:
        a = appuis[0]
        Mo = sum(c.P * (c.a - a.x) for c in pts) + sum(c.resultante * (c.xc - a.x) for c in rep)
        etapes.append(rf"\sum F_y=0\;\Rightarrow\;R_{a.nom}=\sum F_i={R[a.nom]:.3f}\ \text{{kN}}")
        etapes.append(rf"\sum M_{{/{a.nom}}}=0\;\Rightarrow\;M_{a.nom}={reactions[0].M:.3f}\ \text{{kN·m}}"
                      rf"\quad(\textstyle\sum F_i\,(x_i-x_{a.nom})={Mo:.3f})")
    else:
        etapes.append(r"\text{Méthode des déplacements (rigidité) : }[K]\{u\}=\{F\}"
                      r"\text{, éléments de poutre d'Euler-Bernoulli}")
        etapes.append(r"[k_e]=\dfrac{EI}{l^3}\begin{bmatrix}12&6l&-12&6l\\6l&4l^2&-6l&2l^2\\"
                      r"-12&-6l&12&-6l\\6l&2l^2&-6l&4l^2\end{bmatrix}"
                      r"\quad\{F_e\}_q=q\left\{\tfrac{l}{2},\tfrac{l^2}{12},\tfrac{l}{2},-\tfrac{l^2}{12}\right\}")
        etapes.append(r"\text{Conditions d'appui : } f=0\ \text{(tous)}\ ;\ \theta=0\ \text{(encastrements)}"
                      r"\qquad \{R\}=[K]\{u\}-\{F\}")
        for rc in reactions:
            ligne = rf"R_{rc.appui.nom}={rc.R:.3f}\ \text{{kN}}"
            if rc.appui.type == ENCASTREMENT:
                ligne += rf"\qquad M_{rc.appui.nom}={rc.M:.3f}\ \text{{kN·m}}"
            etapes.append(ligne)
    somme = sum(rc.R for rc in reactions)
    etapes.append(rf"\text{{Contrôle : }}\sum R_i={somme:.3f}\ \text{{kN}}=\sum F_i={F_tot:.3f}\ \text{{kN}}")

    # ------------------------------------------------- 3. découpage tronçons
    bornes = {0.0, L}
    bornes.update(a.x for a in appuis)
    bornes.update(c.a for c in pts)
    for c in rep:
        bornes.update((c.x1, c.x2))
    bornes = sorted(bornes)

    etapes.append(r"\textbf{3. Méthode des coupures : expressions de } V(x) \textbf{ et } M(x)")
    etapes.append(r"V(x)=\sum_{x_j<x}R_j-\sum_{x_i<x}F_i \qquad "
                  r"M(x)=\sum_{x_j<x}\big[R_j\,(x-x_j)+M_j\big]-\sum_{x_i<x}F_i\,(x-x_i)")

    troncons = []
    for x0, x1 in zip(bornes[:-1], bornes[1:]):
        xm = 0.5 * (x0 + x1)
        V = Poly([0.0])
        M = Poly([0.0])
        for rc in reactions:
            if rc.appui.x < xm:
                V = V + rc.R
                M = M + Poly([-rc.appui.x, 1.0]) * rc.R + Mz[rc.appui.nom]
        for c in pts:
            if c.a < xm:
                V = V - c.P
                M = M - Poly([-c.a, 1.0]) * c.P
        for c in rep:
            if c.x2 <= xm:                       # charge entièrement à gauche
                V = V - c.resultante
                M = M - Poly([-c.xc, 1.0]) * c.resultante
            elif c.x1 < xm:                      # coupure dans la charge
                V = V - Poly([-c.x1, 1.0]) * c.q
                M = M - Poly([-c.x1, 1.0]) ** 2 * (c.q / 2)
        troncons.append((x0, x1, V, M))
        etapes.append(rf"{x0:.2f}\le x\le{x1:.2f}\ \text{{m}}:\quad V(x)={_fmt_poly(V)}"
                      rf"\quad;\quad M(x)={_fmt_poly(M)}")

    # --------------------------------------------------------- échantillonnage
    x = noeuds
    Vx = np.zeros_like(x)
    Mx = np.zeros_like(x)
    for (x0, x1, pV, pM) in troncons:
        msk = (x >= x0) & (x <= x1)
        Vx[msk] = pV(x[msk])
        Mx[msk] = pM(x[msk])
    Vx[0] = troncons[0][2](0.0)
    Mx[0] = troncons[0][3](0.0)
    f = w * 1000.0                                           # mm, > 0 vers le bas

    # ------------------------------------------------------------ 4. déformée
    etapes.append(r"\textbf{4. Déformée : équation de la ligne élastique}")
    etapes.append(r"E\,I\,\dfrac{d^2 f}{dx^2}=-M(x)\quad(f>0\text{ vers le bas})")
    cl = [rf"f({a.x:g})=0" + (rf",\ \theta({a.x:g})=0" if a.type == ENCASTREMENT else "") for a in appuis]
    etapes.append(r"\text{Conditions aux appuis : }" + r"\ ;\ ".join(cl))
    etapes.append(rf"EI={EI:,.1f}\ \text{{kN·m}}^2".replace(",", r"\,"))

    res = ResultatPoutre(appuis, L, EI, x, Vx, Mx, f, reactions, h, troncons, etapes, alertes)
    i = int(np.argmax(np.abs(f)))
    etapes.append(rf"f_{{max}}={abs(f[i]):.3f}\ \text{{mm}}\ \text{{à }}x={x[i]:.3f}\ \text{{m}}"
                  rf"\quad\left(L/f={L * 1000 / max(abs(f[i]), 1e-12):.0f}\right)")
    return res


# -----------------------------------------------------------------------------
def formules_cas_simples(appuis: list[Appui], L: float, EI: float,
                         ponctuelles: list[ChargePonctuelle],
                         reparties: list[ChargeRepartie]) -> list[str]:
    """Formules de référence (formulaire) pour contrôler les cas classiques."""
    out = []
    try:
        ap, _ = preparer_appuis([Appui(a.x, a.type) for a in appuis], L)
    except ValueError:
        return out
    pts = [c for c in ponctuelles if abs(c.P) > 0]
    rep = [c for c in reparties if abs(c.q) > 0]
    full_q = len(rep) == 1 and rep[0].x1 <= 1e-9 and abs(rep[0].x2 - L) < 1e-9 and not pts
    p_mil = len(pts) == 1 and not rep and abs(pts[0].a - L / 2) < 1e-9
    q = rep[0].q if full_q else 0.0
    P = pts[0].P if p_mil else 0.0
    ext = [a for a in ap if a.x <= 1e-9 or a.x >= L - 1e-9]
    enc = [a.type == ENCASTREMENT for a in ap]
    kN = r"\ \text{kN}"
    kNm = r"\ \text{kN·m}"
    mm = r"\ \text{mm}"
    deux_ext = len(ap) == 2 and len(ext) == 2
    if deux_ext and not any(enc):                                   # isostatique
        if full_q:
            out += [rf"M_{{max}}=\dfrac{{qL^2}}{{8}}={q * L ** 2 / 8:.3f}{kNm}",
                    rf"f_{{max}}=\dfrac{{5\,qL^4}}{{384\,EI}}={5 * q * L ** 4 / (384 * EI) * 1000:.3f}{mm}"]
        if p_mil:
            out += [rf"M_{{max}}=\dfrac{{PL}}{{4}}={P * L / 4:.3f}{kNm}",
                    rf"f_{{max}}=\dfrac{{PL^3}}{{48\,EI}}={P * L ** 3 / (48 * EI) * 1000:.3f}{mm}"]
    elif len(ap) == 1 and ap[0].x <= 1e-9:                          # console
        if full_q:
            out += [rf"M_A=-\dfrac{{qL^2}}{{2}}={-q * L ** 2 / 2:.3f}{kNm}",
                    rf"f_{{max}}=\dfrac{{qL^4}}{{8\,EI}}={q * L ** 4 / (8 * EI) * 1000:.3f}{mm}"]
        if len(pts) == 1 and not rep and abs(pts[0].a - L) < 1e-9:
            P = pts[0].P
            out += [rf"M_A=-PL={-P * L:.3f}{kNm}",
                    rf"f_{{max}}=\dfrac{{PL^3}}{{3\,EI}}={P * L ** 3 / (3 * EI) * 1000:.3f}{mm}"]
    elif deux_ext and all(enc):                                     # bi-encastrée
        if full_q:
            out += [rf"M_A=M_B=-\dfrac{{qL^2}}{{12}}={-q * L ** 2 / 12:.3f}{kNm}",
                    rf"M_{{L/2}}=\dfrac{{qL^2}}{{24}}={q * L ** 2 / 24:.3f}{kNm}",
                    rf"f_{{max}}=\dfrac{{qL^4}}{{384\,EI}}={q * L ** 4 / (384 * EI) * 1000:.3f}{mm}"]
        if p_mil:
            out += [rf"M_A=M_B=-\dfrac{{PL}}{{8}}={-P * L / 8:.3f}{kNm}",
                    rf"f_{{max}}=\dfrac{{PL^3}}{{192\,EI}}={P * L ** 3 / (192 * EI) * 1000:.3f}{mm}"]
    elif deux_ext and any(enc):                                     # encastrée – appuyée
        if full_q:
            out += [rf"M_{{enc}}=-\dfrac{{qL^2}}{{8}}={-q * L ** 2 / 8:.3f}{kNm}",
                    rf"R_{{appui}}=\dfrac{{3\,qL}}{{8}}={3 * q * L / 8:.3f}{kN}",
                    rf"f_{{max}}=\dfrac{{qL^4}}{{185\,EI}}={q * L ** 4 / (184.6 * EI) * 1000:.3f}{mm}"]
        if p_mil:
            out += [rf"M_{{enc}}=-\dfrac{{3PL}}{{16}}={-3 * P * L / 16:.3f}{kNm}"]
    elif (len(ap) == 3 and len(ext) == 2 and not any(enc) and abs(ap[1].x - L / 2) < 1e-9 and full_q):
        l = L / 2                                                   # continue 2 travées égales
        out += [rf"M_B=-\dfrac{{q\,l^2}}{{8}}={-q * l * l / 8:.3f}{kNm}\quad(l=L/2)",
                rf"R_B=\dfrac{{5\,q\,l}}{{4}}={5 * q * l / 4:.3f}{kN}\qquad R_A=R_C=\dfrac{{3\,q\,l}}{{8}}"
                rf"={3 * q * l / 8:.3f}{kN}"]
    return out
