"""
core/pdf_export.py
==================
Génération des notes de calcul PDF avec fpdf2.

La police DejaVu Sans (fournie avec Matplotlib) est utilisée afin de
supporter les caractères spéciaux (τ, σ, λ, Ø, ≤, ², ³ …).
"""
from __future__ import annotations

import io
import os
import re
from datetime import datetime

import matplotlib
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.fonts import FontFace

CONTACT_EMAIL = "mohamed-malek.kaddour@enis.tn"
_FONT_DIR = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
BLEU = (15, 76, 129)
GRIS = (100, 116, 139)


def _groupe(s: str, i: int) -> tuple[str, int]:
    """Lit un groupe {…} équilibré commençant à l'indice i ; renvoie (contenu, indice de fin)."""
    while i < len(s) and s[i] == " ":
        i += 1
    if i >= len(s) or s[i] != "{":
        return (s[i] if i < len(s) else ""), i + 1
    prof, j = 0, i
    while j < len(s):
        if s[j] == "{":
            prof += 1
        elif s[j] == "}":
            prof -= 1
            if prof == 0:
                return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def _structures(s: str) -> str:
    """Remplace récursivement \\frac{a}{b} -> (a)/(b), \\sqrt{x} -> √(x), \\text{x} -> x."""
    out, i = "", 0
    while i < len(s):
        m = re.match(r"\\(dfrac|tfrac|frac|sqrt|textbf|text)", s[i:])
        if not m:
            out += s[i]
            i += 1
            continue
        cmd = m.group(1)
        i += len(m.group(0))
        if cmd.endswith("frac"):
            num, i = _groupe(s, i)
            den, i = _groupe(s, i)
            num, den = _structures(num), _structures(den)
            simple = lambda t: re.fullmatch(r"[\w.,²³⁴]+", t.replace("{,}", ","))  # noqa: E731
            out += (num if simple(num) else f"({num})") + "/" + (den if simple(den) else f"({den})")
        elif cmd == "sqrt":
            x, i = _groupe(s, i)
            out += f"√({_structures(x)})"
        else:
            x, i = _groupe(s, i)
            out += _structures(x)
    return out


def latex_vers_texte(s: str) -> str:
    """Conversion simplifiée LaTeX -> texte lisible (pour le PDF)."""
    s = s.replace("{,}", ",")
    s = _structures(s)
    rep = {
        r"\left": "", r"\right": "", r"\,": " ", r"\;": " ", r"\qquad": "    ", r"\quad": "   ",
        r"\ ": " ", r"\cdot": "·", r"\times": "×", r"\le": "≤", r"\ge": "≥", r"\Rightarrow": "⇒",
        r"\to": " → ", r"\pi": "π", r"\tau": "τ", r"\bar": "", r"\gamma": "γ", r"\varnothing": "Ø",
        r"\theta": "θ", r"\cot": "cot", r"\nu": "ν", r"\rho": "ρ", r"\sum": "Σ", r"\int": "∫",
        r"\alpha": "α", r"\lambda": "λ", r"\sigma": "σ", r"\lceil": "⌈", r"\rceil": "⌉",
        r"\circ": "°", r"\%": "%", r"\tan": "tan",
    }
    for k, v in rep.items():
        s = s.replace(k, v)
    sup = {"2": "²", "3": "³", "4": "⁴"}
    s = re.sub(r"\^\{?([234])\}?", lambda m: sup[m.group(1)], s)
    s = re.sub(r"\^\{([^}]*)\}", r"^\1", s)
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    return re.sub(r"[ ]{2,}", " ", s).strip()


class NoteDeCalcul(FPDF):
    """Mise en page standard d'une note de calcul."""

    def __init__(self, titre: str, projet: str = "", auteur: str = ""):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.titre = titre
        self.projet = projet
        self.auteur = auteur
        self.add_font("DejaVu", "", os.path.join(_FONT_DIR, "DejaVuSans.ttf"))
        self.add_font("DejaVu", "B", os.path.join(_FONT_DIR, "DejaVuSans-Bold.ttf"))
        self.add_font("DejaVu", "I", os.path.join(_FONT_DIR, "DejaVuSans-Oblique.ttf"))
        self.set_auto_page_break(True, margin=18)
        self.set_margins(15, 15, 15)
        self.add_page()
        self._entete()

    # ---------------------------------------------------------------- en-tête
    def header(self):
        if self.page_no() > 1:
            self.set_font("DejaVu", "I", 8)
            self.set_text_color(*GRIS)
            self.cell(0, 6, f"{self.titre} — {self.projet}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_draw_color(*BLEU)
            self.line(15, self.get_y(), 195, self.get_y())
            self.ln(3)

    def footer(self):
        self.set_y(-13)
        self.set_font("DejaVu", "I", 7.5)
        self.set_text_color(*GRIS)
        self.cell(0, 5, f"Note générée par RDM & BA Pro — Contact : {CONTACT_EMAIL} — "
                        f"Page {self.page_no()}/{{nb}}", align="C")

    def _entete(self):
        self.set_fill_color(*BLEU)
        self.rect(0, 0, 210, 34, "F")
        self.set_xy(15, 8)
        self.set_text_color(255, 255, 255)
        self.set_font("DejaVu", "B", 17)
        self.cell(0, 9, "NOTE DE CALCUL", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("DejaVu", "", 11.5)
        self.cell(0, 7, self.titre, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(40)
        self.set_text_color(30, 41, 59)
        self.set_font("DejaVu", "", 9)
        infos = [("Projet", self.projet or "—"), ("Auteur", self.auteur or "—"),
                 ("Date", datetime.now().strftime("%d/%m/%Y %H:%M"))]
        for k, v in infos:
            self.set_font("DejaVu", "B", 9)
            self.cell(25, 5.5, f"{k} :")
            self.set_font("DejaVu", "", 9)
            self.cell(0, 5.5, v, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)

    # ---------------------------------------------------------- briques
    def titre_section(self, texte: str):
        self.ln(2)
        self.set_font("DejaVu", "B", 12)
        self.set_text_color(*BLEU)
        self.cell(0, 8, texte, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*BLEU)
        self.line(15, self.get_y(), 80, self.get_y())
        self.ln(2)
        self.set_text_color(30, 41, 59)

    def paragraphe(self, texte: str, taille: float = 9.5, style: str = ""):
        self.set_font("DejaVu", style, taille)
        self.multi_cell(0, 5, texte, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def tableau(self, lignes: list[tuple], entetes: tuple | None = None, largeurs: tuple | None = None):
        n = len(lignes[0]) if lignes else len(entetes or ())
        largeurs = largeurs or tuple([180 / n] * n)
        self.set_font("DejaVu", "", 9)
        style_entete = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=BLEU)
        with self.table(col_widths=largeurs, text_align="LEFT", line_height=6,
                        headings_style=style_entete, first_row_as_headings=bool(entetes),
                        borders_layout="HORIZONTAL_LINES") as t:
            if entetes:
                r = t.row()
                for e in entetes:
                    r.cell(str(e))
            for lg in lignes:
                r = t.row()
                for v in lg:
                    r.cell(str(v))
        self.ln(2)

    def etapes(self, etapes: list[str]):
        self.set_font("DejaVu", "", 8.8)
        for e in etapes:
            txt = latex_vers_texte(e)
            if r"\textbf" in e:
                self.set_font("DejaVu", "B", 9.2)
                self.multi_cell(0, 5.2, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                self.set_font("DejaVu", "", 8.8)
            else:
                self.multi_cell(0, 5, "   " + txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def image_png(self, png: bytes, largeur: float = 170):
        self.image(io.BytesIO(png), w=largeur, x=(210 - largeur) / 2)
        self.ln(2)

    def verifications(self, verifs: list[tuple]):
        lignes = [(lib, "✔ Vérifié" if ok else "✘ Non vérifié", det) for lib, ok, det in verifs]
        self.tableau(lignes, ("Vérification", "Statut", "Détail"), (70, 28, 82))

    def sortie(self) -> bytes:
        self.alias_nb_pages()
        return bytes(self.output())


def avertissement(pdf: NoteDeCalcul):
    pdf.ln(4)
    pdf.set_text_color(*GRIS)
    pdf.paragraphe("Avertissement : cette note est un outil d'aide au calcul. Les résultats doivent être "
                   "vérifiés et validés par un ingénieur qualifié avant toute exécution.", 8, "I")
