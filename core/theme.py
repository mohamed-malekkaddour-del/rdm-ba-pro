"""
core/theme.py
=============
Charte graphique unique de l'application (écran, graphiques et PDF).

Toutes les couleurs sont définies ici afin de garantir la cohérence entre
l'interface Streamlit, les graphiques Plotly et la note de calcul PDF.
"""

# --- Interface (style « studio » : indigo / violet, fond dégradé clair) -----
FOND = "#F8FAFC"            # haut du dégradé de fond (bas : #EEF2FF)
FOND_BAS = "#EEF2FF"
CARTE = "#FFFFFF"
BORDURE = "#E2E8F0"
BORDURE_INDIGO = "#E0E7FF"
PRIMAIRE = "#4338CA"        # indigo foncé
INDIGO = "#6366F1"
VIOLET = "#8B5CF6"
NUIT = "#0F172A"            # titres
ENCRE = "#1E1B4B"           # valeurs
PRIMAIRE_CLAIR = "#EEF2FF"
ACCENT = "#F43F5E"          # rose-rouge : efforts critiques, charges
TEXTE = "#0F172A"
TEXTE_2 = "#64748B"
SUCCES = "#059669"
ERREUR = "#E11D48"

# --- Grandeurs mécaniques à l'écran (une couleur par grandeur) ----------------
C_V = "#4F46E5"             # effort tranchant : indigo
C_M = "#DB2777"             # moment fléchissant : framboise
C_F = "#0D9488"             # flèche / déformée : sarcelle
C_ACIER = "#1E1B4B"         # armatures
C_CADRE = "#6366F1"         # cadres en zone courante
C_CRITIQUE = "#F43F5E"      # cadres en zone critique

# --- Grille millimétrée discrète ---------------------------------------------
GRILLE_MAJ = "#E2E8F0"
GRILLE_MIN = "#F1F5F9"

# --- PDF (RVB) -----------------------------------------------------------------
PDF_TEXTE = (17, 24, 39)          # #111827
PDF_NOIR = (0, 0, 0)
PDF_MARINE = (27, 54, 93)         # #1B365D
PDF_BLANC = (255, 255, 255)
PDF_LIGNE_PAIRE = (243, 244, 246)  # #F3F4F6
PDF_BORDURE = (156, 163, 175)     # #9CA3AF
PDF_ACCENT = (192, 87, 26)        # orange foncé lisible à l'impression
PDF_SUCCES = (30, 123, 74)
PDF_ERREUR = (176, 58, 46)


def rgba(hex_couleur: str, alpha: float) -> str:
    """Convertit '#RRGGBB' en 'rgba(r,g,b,a)' (remplissages Plotly)."""
    r, g, b = (int(hex_couleur[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"
