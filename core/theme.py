"""
core/theme.py
=============
Charte graphique unique de l'application (écran, graphiques et PDF).

Toutes les couleurs sont définies ici afin de garantir la cohérence entre
l'interface Streamlit, les graphiques Plotly et la note de calcul PDF.
"""

# --- Interface --------------------------------------------------------------
FOND = "#F4F6F9"            # fond général gris très clair
CARTE = "#FFFFFF"           # cartes
BORDURE = "#D5DBE3"         # bordures fines
PRIMAIRE = "#1B365D"        # bleu acier / marine
PRIMAIRE_CLAIR = "#E8EDF4"
ACCENT = "#E67E22"          # orange technique : efforts critiques
TEXTE = "#111827"
TEXTE_2 = "#4B5563"
SUCCES = "#1E7B4A"
ERREUR = "#B03A2E"

# --- Grandeurs mécaniques (couleurs sombres et saturées : écran + impression)
C_V = "#0B3C8C"             # effort tranchant : bleu foncé
C_M = "#A93226"             # moment fléchissant : rouge brique
C_F = "#1D6B3A"             # flèche / déformée : vert foncé
C_ACIER = "#111827"         # armatures
C_CADRE = "#0B3C8C"         # cadres en zone courante
C_CRITIQUE = "#C0571A"      # cadres en zone critique (orange foncé)

# --- Grille « papier millimétré » ---------------------------------------------
GRILLE_MAJ = "#AEB8C5"
GRILLE_MIN = "#E3E8EE"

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
