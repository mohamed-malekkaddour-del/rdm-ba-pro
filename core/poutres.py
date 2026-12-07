"""
core/poutres.py
===============
Analyse statique de poutres isostatiques (RDM) :

    * Poutre sur deux appuis simples (appui double en A, appui simple en B)
    * Poutre console (encastrée en x = 0, libre en x = L)

Chargements : forces ponctuelles P (kN) et charges réparties q (kN/m) sur
un tronçon [x1, x2] (charge uniforme totale si x1 = 0 et x2 = L).

Convention de signes (convention « génie civil ») :
    * Charges positives vers le bas.
    * V(x) : effort tranchant à gauche de la section,  V = dM/dx.
    * M(x) > 0 : moment fléchissant positif = fibre inférieure tendue.
    * Flèche f(x) > 0 vers le bas.

Méthode :
    1. Réactions par les équations d'équilibre (ΣF = 0, ΣM = 0).
    2. V(x) et M(x) exacts, par tronçons (polynômes de degré 1 et 2)
       obtenus par la méthode des coupures.
    3. Déformée par double intégration de l'équation de la ligne
       élastique  EI·y'' = -M(x)  (intégration numérique fine, SciPy),
       avec les conditions aux limites du type d'appui.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from numpy.polynomial import Polynomial as Poly
from scipy.integrate import cumulative_trapezoid

APPUIS_SIMPLES = "Appuis simples (isostatique)"
CONSOLE = "Console (encastrée à gauche)"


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
class ResultatPoutre:
    type_appui: str
    L: float
    EI: float                        # kN·m²
    x: np.ndarray
    V: np.ndarray                    # kN
    M: np.ndarray                    # kN·m
    f: np.ndarray                    # mm (positif vers le bas)
    RA: float
    RB: float
    MA: float                        # moment d'encastrement (console)
    troncons: list = field(default_factory=list)     # [(x0, x1, polyV, polyM)]
    etapes: list = field(default_factory=list)       # étapes LaTeX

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


def analyser_poutre(type_appui: str, L: float, EI: float,
                    ponctuelles: list[ChargePonctuelle],
                    reparties: list[ChargeRepartie],
                    n_points: int = 2001) -> ResultatPoutre:
    """Analyse complète d'une poutre isostatique."""
    if L <= 0:
        raise ValueError("La portée L doit être strictement positive.")
    if EI <= 0:
        raise ValueError("La rigidité EI doit être strictement positive.")

    # Nettoyage / bornage des charges
    pts = [c for c in ponctuelles if abs(c.P) > 0 and 0 <= c.a <= L]
    rep = []
    for c in reparties:
        x1, x2 = sorted((max(0.0, c.x1), min(L, c.x2)))
        if abs(c.q) > 0 and x2 > x1:
            rep.append(ChargeRepartie(c.q, x1, x2))

    F_tot = sum(c.P for c in pts) + sum(c.resultante for c in rep)
    M_O = sum(c.P * c.a for c in pts) + sum(c.resultante * c.xc for c in rep)

    etapes: list[str] = []
    # ---------------------------------------------------------------- réactions
    etapes.append(r"\textbf{1. Équations d'équilibre statique}")
    if type_appui == APPUIS_SIMPLES:
        RB = M_O / L
        RA = F_tot - RB
        MA = 0.0
        etapes.append(r"\sum M_{/A}=0\;\Rightarrow\; R_B\,L-\sum F_i\,x_i=0")
        etapes.append(rf"R_B=\dfrac{{{M_O:.3f}}}{{{L:.3f}}}={RB:.3f}\ \text{{kN}}")
        etapes.append(rf"\sum F_y=0\;\Rightarrow\;R_A=\sum F_i-R_B={F_tot:.3f}-{RB:.3f}={RA:.3f}\ \text{{kN}}")
    else:
        RA = F_tot
        RB = 0.0
        MA = -M_O
        etapes.append(rf"\sum F_y=0\;\Rightarrow\;R_A=\sum F_i={RA:.3f}\ \text{{kN}}")
        etapes.append(rf"\sum M_{{/A}}=0\;\Rightarrow\;M_A=-\sum F_i\,x_i={MA:.3f}\ \text{{kN·m}}")

    # ------------------------------------------------------- découpage tronçons
    bornes = {0.0, L}
    bornes.update(c.a for c in pts)
    for c in rep:
        bornes.update((c.x1, c.x2))
    bornes = sorted(bornes)

    etapes.append(r"\textbf{2. Méthode des coupures : expressions de } V(x) \textbf{ et } M(x)")
    etapes.append(r"V(x)=R_A-\sum_{x_i<x}F_i \qquad M(x)=M_A+R_A\,x-\sum_{x_i<x}F_i\,(x-x_i)")

    troncons = []
    for x0, x1 in zip(bornes[:-1], bornes[1:]):
        xm = 0.5 * (x0 + x1)
        V = Poly([RA])
        M = Poly([MA, RA])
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
        etapes.append(
            rf"{x0:.2f}\le x\le{x1:.2f}\ \text{{m}}:\quad V(x)={_fmt_poly(V)}"
            rf"\quad;\quad M(x)={_fmt_poly(M)}"
        )

    # --------------------------------------------------------- échantillonnage
    x = np.unique(np.concatenate([np.linspace(0, L, n_points), np.array(bornes)]))
    Vx = np.zeros_like(x)
    Mx = np.zeros_like(x)
    for (x0, x1, pV, pM) in troncons:
        msk = (x >= x0) & (x <= x1)
        Vx[msk] = pV(x[msk])
        Mx[msk] = pM(x[msk])
    # Valeurs aux appuis : on affiche la valeur « juste à droite » de l'appui A
    Vx[0] = troncons[0][2](0.0)

    # ------------------------------------------------------------ déformée
    # EI·y'' = -M  (y positif vers le bas : flèche)
    courbure = -Mx / EI                                      # 1/m
    theta = cumulative_trapezoid(courbure, x, initial=0.0)   # rotation (rad)
    y = cumulative_trapezoid(theta, x, initial=0.0)          # m
    if type_appui == APPUIS_SIMPLES:
        # y(0) = 0 et y(L) = 0  -> on retranche la droite y(L)·x/L
        y = y - y[-1] * x / L
    # console : y(0) = 0 et y'(0) = 0, déjà satisfaites par construction
    f = y * 1000.0                                           # mm, >0 vers le bas

    etapes.append(r"\textbf{3. Déformée : équation de la ligne élastique}")
    etapes.append(r"E\,I\,\dfrac{d^2 f}{dx^2}=-M(x)\quad(f>0\text{ vers le bas})")
    etapes.append(r"\theta(x)=-\dfrac{1}{EI}\int_0^x M(s)\,ds + C_1\qquad f(x)=\int_0^x\theta(s)\,ds + C_2")
    if type_appui == APPUIS_SIMPLES:
        etapes.append(r"\text{C.L. : } f(0)=0\Rightarrow C_2=0\ ;\ f(L)=0\Rightarrow C_1")
    else:
        etapes.append(r"\text{C.L. (encastrement) : } f(0)=0\ ;\ \theta(0)=0\Rightarrow C_1=C_2=0")
    etapes.append(rf"EI={EI:,.1f}\ \text{{kN·m}}^2".replace(",", r"\,"))

    res = ResultatPoutre(type_appui, L, EI, x, Vx, Mx, f, RA, RB, MA, troncons, etapes)
    i = int(np.argmax(np.abs(f)))
    etapes.append(rf"f_{{max}}={abs(f[i]):.3f}\ \text{{mm}}\ \text{{à }}x={x[i]:.3f}\ \text{{m}}"
                  rf"\quad\left(L/f={L * 1000 / max(abs(f[i]), 1e-12):.0f}\right)")
    return res


def formules_cas_simples(type_appui: str, L: float, EI: float,
                         ponctuelles: list[ChargePonctuelle],
                         reparties: list[ChargeRepartie]) -> list[str]:
    """Formules de référence (formulaire) pour contrôler les cas classiques."""
    out = []
    pts = [c for c in ponctuelles if abs(c.P) > 0]
    rep = [c for c in reparties if abs(c.q) > 0]
    full_q = len(rep) == 1 and rep[0].x1 <= 1e-9 and abs(rep[0].x2 - L) < 1e-9
    if type_appui == APPUIS_SIMPLES:
        if full_q and not pts:
            q = rep[0].q
            out += [rf"M_{{max}}=\dfrac{{qL^2}}{{8}}={q * L ** 2 / 8:.3f}\ \text{{kN·m}}",
                    rf"f_{{max}}=\dfrac{{5\,qL^4}}{{384\,EI}}={5 * q * L ** 4 / (384 * EI) * 1000:.3f}\ \text{{mm}}"]
        if len(pts) == 1 and not rep and abs(pts[0].a - L / 2) < 1e-9:
            P = pts[0].P
            out += [rf"M_{{max}}=\dfrac{{PL}}{{4}}={P * L / 4:.3f}\ \text{{kN·m}}",
                    rf"f_{{max}}=\dfrac{{PL^3}}{{48\,EI}}={P * L ** 3 / (48 * EI) * 1000:.3f}\ \text{{mm}}"]
    else:
        if full_q and not pts:
            q = rep[0].q
            out += [rf"M_A=-\dfrac{{qL^2}}{{2}}={-q * L ** 2 / 2:.3f}\ \text{{kN·m}}",
                    rf"f_{{max}}=\dfrac{{qL^4}}{{8\,EI}}={q * L ** 4 / (8 * EI) * 1000:.3f}\ \text{{mm}}"]
        if len(pts) == 1 and not rep and abs(pts[0].a - L) < 1e-9:
            P = pts[0].P
            out += [rf"M_A=-PL={-P * L:.3f}\ \text{{kN·m}}",
                    rf"f_{{max}}=\dfrac{{PL^3}}{{3\,EI}}={P * L ** 3 / (3 * EI) * 1000:.3f}\ \text{{mm}}"]
    return out
