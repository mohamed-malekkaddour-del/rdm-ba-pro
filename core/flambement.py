"""
core/flambement.py
==================
Flambement d'Euler des poteaux élastiques.

    P_cr = π²·E·I_min / L_f²         avec  L_f = K · L0
    σ_cr = P_cr / A                  λ = L_f / i_min

Coefficients de longueur de flambement K (théoriques, Euler) :
    bi-articulé              K = 1.0
    encastré – libre         K = 2.0
    encastré – articulé      K = 0.7
    bi-encastré              K = 0.5
"""
from __future__ import annotations

import math
from dataclasses import dataclass

CONDITIONS_APPUI = {
    "Articulé – Articulé": 1.0,
    "Encastré – Libre": 2.0,
    "Encastré – Articulé": 0.7,
    "Encastré – Encastré": 0.5,
}


@dataclass
class ResultatFlambement:
    condition: str
    K: float
    L0: float          # m
    Lf: float          # m
    E: float           # MPa
    I: float           # cm⁴
    A: float           # cm²
    Pcr: float         # kN
    sigma_cr: float    # MPa
    i_min: float       # cm
    lam: float         # élancement (-)
    N: float           # kN, effort appliqué
    fy: float          # MPa, limite élastique (pour élancement critique)

    @property
    def coef_securite(self) -> float:
        return self.Pcr / self.N if self.N > 0 else float("inf")

    @property
    def lambda_limite(self) -> float:
        """Élancement limite d'Euler : λ_E = π √(E / fy)."""
        return math.pi * math.sqrt(self.E / self.fy) if self.fy > 0 else float("nan")

    @property
    def euler_valide(self) -> bool:
        """Euler n'est valide que si σ_cr ≤ fy (domaine élastique)."""
        return self.sigma_cr <= self.fy


def charge_critique(condition: str, L0: float, E: float, I: float, A: float,
                    N: float = 0.0, fy: float = 235.0) -> ResultatFlambement:
    """
    Paramètres
        L0 : longueur libre (m)  ;  E : module d'Young (MPa)
        I  : inertie minimale (cm⁴) ; A : aire (cm²) ; N : effort de compression (kN)
    """
    if L0 <= 0 or E <= 0 or I <= 0 or A <= 0:
        raise ValueError("L0, E, I et A doivent être strictement positifs.")
    K = CONDITIONS_APPUI[condition]
    Lf = K * L0
    EI = E * 1e3 * I * 1e-8                       # kN·m²
    Pcr = math.pi ** 2 * EI / Lf ** 2             # kN
    sigma = Pcr * 1e3 / (A * 1e2)                 # N/mm² = MPa
    i_min = math.sqrt(I / A)                      # cm
    lam = Lf * 100 / i_min
    return ResultatFlambement(condition, K, L0, Lf, E, I, A, Pcr, sigma, i_min, lam, N, fy)


def courbe_Pcr(condition: str, E: float, I: float, L_max: float, n: int = 200, L_min: float | None = None):
    """Courbe P_cr(L0) pour le graphique, entre L_min (défaut L_max/6) et L_max."""
    K = CONDITIONS_APPUI[condition]
    EI = E * 1e3 * I * 1e-8
    L_min = L_max / 6 if L_min is None else L_min
    Ls = [L_min + (L_max - L_min) * k / (n - 1) for k in range(n)]
    return Ls, [math.pi ** 2 * EI / (K * L) ** 2 for L in Ls]
