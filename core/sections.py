"""
core/sections.py
================
Propriétés géométriques des sections usuelles (RDM).

Convention :
    - Unités d'entrée : cm  ->  sorties en cm, cm², cm³, cm⁴.
    - Repère : origine au coin inférieur gauche du rectangle enveloppe,
      axe y vertical vers le haut, axe z horizontal.
    - Ix  = moment d'inertie par rapport à l'axe horizontal passant par G
            (flexion « forte » pour une poutre fléchie verticalement).
    - Iy  = moment d'inertie par rapport à l'axe vertical passant par G.

Les sections composées (T, I) sont traitées comme un assemblage de
rectangles et le théorème de Huygens est appliqué :  I_G = Σ (I_i + A_i·d_i²).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class Rect:
    """Rectangle élémentaire : largeur b, hauteur h, coin inférieur gauche (z0, y0)."""
    b: float
    h: float
    z0: float
    y0: float

    @property
    def A(self) -> float:
        return self.b * self.h

    @property
    def zc(self) -> float:
        return self.z0 + self.b / 2

    @property
    def yc(self) -> float:
        return self.y0 + self.h / 2

    @property
    def Ix_own(self) -> float:
        return self.b * self.h ** 3 / 12

    @property
    def Iy_own(self) -> float:
        return self.h * self.b ** 3 / 12


@dataclass
class SectionResult:
    nom: str
    A: float            # cm²
    zG: float           # cm (depuis le bord gauche)
    yG: float           # cm (depuis la fibre inférieure)
    Ix: float           # cm⁴
    Iy: float           # cm⁴
    H: float            # hauteur totale (cm)
    B: float            # largeur totale (cm)
    rects: list = field(default_factory=list)   # pour le dessin
    circle: float | None = None                 # diamètre si circulaire
    etapes: list = field(default_factory=list)  # étapes de calcul (texte LaTeX)

    # --- grandeurs dérivées --------------------------------------------------
    @property
    def v_sup(self) -> float:
        """Distance de G à la fibre supérieure (cm)."""
        return self.H - self.yG

    @property
    def v_inf(self) -> float:
        """Distance de G à la fibre inférieure (cm)."""
        return self.yG

    @property
    def Wx(self) -> float:
        """Module de résistance élastique minimal / axe x (cm³)."""
        return self.Ix / max(self.v_sup, self.v_inf)

    @property
    def Wy(self) -> float:
        return self.Iy / (self.B / 2)

    @property
    def ix(self) -> float:
        """Rayon de giration / axe x (cm)."""
        return math.sqrt(self.Ix / self.A)

    @property
    def iy(self) -> float:
        return math.sqrt(self.Iy / self.A)

    @property
    def i_min(self) -> float:
        return min(self.ix, self.iy)

    @property
    def I_min(self) -> float:
        return min(self.Ix, self.Iy)


# -----------------------------------------------------------------------------
# Assemblage générique de rectangles (Huygens)
# -----------------------------------------------------------------------------
def _assemblage(nom: str, rects: list[Rect], H: float, B: float) -> SectionResult:
    A = sum(r.A for r in rects)
    yG = sum(r.A * r.yc for r in rects) / A
    zG = sum(r.A * r.zc for r in rects) / A
    Ix = sum(r.Ix_own + r.A * (r.yc - yG) ** 2 for r in rects)
    Iy = sum(r.Iy_own + r.A * (r.zc - zG) ** 2 for r in rects)

    etapes = []
    etapes.append(r"\textbf{Décomposition en } %d \textbf{ rectangles}" % len(rects))
    for k, r in enumerate(rects, 1):
        etapes.append(
            rf"R_{k}:\; b={r.b:.2f},\; h={r.h:.2f}\;\Rightarrow\; A_{k}={r.A:.2f}\ \text{{cm}}^2,"
            rf"\; y_{k}={r.yc:.2f}\ \text{{cm}}"
        )
    num = " + ".join(f"{r.A:.1f}\\times{r.yc:.2f}" for r in rects)
    etapes.append(rf"y_G=\dfrac{{\sum A_i\,y_i}}{{\sum A_i}}=\dfrac{{{num}}}{{{A:.2f}}}={yG:.2f}\ \text{{cm}}")
    terms = " + ".join(
        f"\\left(\\tfrac{{{r.b:.1f}\\times{r.h:.1f}^3}}{{12}}+{r.A:.1f}\\times({(r.yc - yG):.2f})^2\\right)"
        for r in rects
    )
    etapes.append(rf"I_x=\sum\left(I_{{i}}+A_i\,d_i^2\right)={terms}")
    etapes.append(rf"I_x={Ix:,.1f}\ \text{{cm}}^4".replace(",", r"\,"))
    return SectionResult(nom, A, zG, yG, Ix, Iy, H, B, rects=rects, etapes=etapes)


# -----------------------------------------------------------------------------
# Sections standards
# -----------------------------------------------------------------------------
def rectangulaire(b: float, h: float) -> SectionResult:
    A = b * h
    Ix = b * h ** 3 / 12
    Iy = h * b ** 3 / 12
    etapes = [
        rf"A=b\cdot h={b:.2f}\times{h:.2f}={A:.2f}\ \text{{cm}}^2",
        rf"y_G=\dfrac{{h}}{{2}}={h / 2:.2f}\ \text{{cm}}\qquad z_G=\dfrac{{b}}{{2}}={b / 2:.2f}\ \text{{cm}}",
        rf"I_x=\dfrac{{b\,h^3}}{{12}}=\dfrac{{{b:.2f}\times{h:.2f}^3}}{{12}}={Ix:,.1f}\ \text{{cm}}^4".replace(",", r"\,"),
        rf"I_y=\dfrac{{h\,b^3}}{{12}}=\dfrac{{{h:.2f}\times{b:.2f}^3}}{{12}}={Iy:,.1f}\ \text{{cm}}^4".replace(",", r"\,"),
    ]
    return SectionResult("Rectangulaire", A, b / 2, h / 2, Ix, Iy, h, b,
                         rects=[Rect(b, h, 0, 0)], etapes=etapes)


def circulaire(D: float, d_int: float = 0.0) -> SectionResult:
    """Section circulaire pleine (d_int = 0) ou tubulaire."""
    A = math.pi * (D ** 2 - d_int ** 2) / 4
    I = math.pi * (D ** 4 - d_int ** 4) / 64
    if d_int > 0:
        etapes = [
            rf"A=\dfrac{{\pi\,(D^2-d^2)}}{{4}}=\dfrac{{\pi\,({D:.2f}^2-{d_int:.2f}^2)}}{{4}}={A:.2f}\ \text{{cm}}^2",
            rf"I_x=I_y=\dfrac{{\pi\,(D^4-d^4)}}{{64}}={I:,.1f}\ \text{{cm}}^4".replace(",", r"\,"),
        ]
    else:
        etapes = [
            rf"A=\dfrac{{\pi\,D^2}}{{4}}=\dfrac{{\pi\times{D:.2f}^2}}{{4}}={A:.2f}\ \text{{cm}}^2",
            rf"y_G=z_G=\dfrac{{D}}{{2}}={D / 2:.2f}\ \text{{cm}}",
            rf"I_x=I_y=\dfrac{{\pi\,D^4}}{{64}}=\dfrac{{\pi\times{D:.2f}^4}}{{64}}={I:,.1f}\ \text{{cm}}^4".replace(",", r"\,"),
        ]
    res = SectionResult("Circulaire" if d_int == 0 else "Tubulaire", A, D / 2, D / 2, I, I, D, D,
                        circle=D, etapes=etapes)
    res.rects = []
    res.d_int = d_int  # type: ignore[attr-defined]
    return res


def en_T(b: float, h: float, b0: float, h0: float) -> SectionResult:
    """Section en T : table b × h0, âme b0 × (h - h0), hauteur totale h."""
    if b0 > b or h0 >= h:
        raise ValueError("Géométrie incohérente : il faut b0 ≤ b et h0 < h.")
    zc = b / 2
    rects = [
        Rect(b0, h - h0, zc - b0 / 2, 0.0),   # âme
        Rect(b, h0, 0.0, h - h0),              # table de compression
    ]
    return _assemblage("En T", rects, h, b)


def en_I(b: float, h: float, tw: float, tf: float, b_inf: float | None = None,
         tf_inf: float | None = None) -> SectionResult:
    """Section en I (symétrique par défaut) : semelles b × tf, âme tw × (h - 2 tf)."""
    b_inf = b if b_inf is None else b_inf
    tf_inf = tf if tf_inf is None else tf_inf
    if tw > min(b, b_inf) or tf + tf_inf >= h:
        raise ValueError("Géométrie incohérente : vérifier tw, tf et h.")
    B = max(b, b_inf)
    zc = B / 2
    rects = [
        Rect(b_inf, tf_inf, zc - b_inf / 2, 0.0),             # semelle inférieure
        Rect(tw, h - tf - tf_inf, zc - tw / 2, tf_inf),       # âme
        Rect(b, tf, zc - b / 2, h - tf),                      # semelle supérieure
    ]
    return _assemblage("En I", rects, h, B)
