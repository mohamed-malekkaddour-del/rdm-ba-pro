"""
core/pdf_export.py
==================
Note de calcul GLOBALE unique (fpdf2) assemblée à partir des modules
mémorisés pendant la session.

Structure : page de garde -> sommaire -> un chapitre par module
(hypothèses, formules détaillées, tableaux, vérifications, schémas)
-> pied de page numéroté sur toutes les pages.

Charte d'impression (contraste élevé) :
    fond blanc pur, texte #111827 en 10 pt, titres et en-têtes de tableaux
    blancs sur bleu marine #1B365D, lignes de tableau alternées blanc / #F3F4F6,
    bordures #9CA3AF, texte de tableau noir.
La police DejaVu Sans (fournie avec Matplotlib) gère τ, σ, λ, Ø, ≤, ², ³…
"""
from __future__ import annotations

import io
import os
import re
from dataclasses import dataclass
from datetime import datetime

import matplotlib
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from core.rapport import ModuleRapport
from core.theme import (PDF_BLANC, PDF_BORDURE, PDF_ERREUR, PDF_LIGNE_PAIRE, PDF_MARINE, PDF_NOIR,
                        PDF_SUCCES, PDF_TEXTE)

CONTACT_EMAIL = "mohamed-malek.kaddour@enis.tn"
APP_NOM = "RDM & BA Pro"
_FONT_DIR = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
TAILLE_TEXTE = 10
LARGEUR_UTILE = 180.0          # A4 (210 mm) - 2 x 15 mm de marges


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
    s = s.replace("{", "").replace("}", "").replace("\\", "").replace("^°", "°")
    return re.sub(r"[ ]{2,}", " ", s).strip()


@dataclass
class InfosProjet:
    projet: str = ""
    element: str = ""
    maitre_ouvrage: str = ""
    auteur: str = ""
    reference: str = ""
    indice: str = "A"


class NoteGlobale(FPDF):
    """Mise en page de la note de calcul globale."""

    def __init__(self, infos: InfosProjet):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.infos = infos
        self.add_font("DejaVu", "", os.path.join(_FONT_DIR, "DejaVuSans.ttf"))
        self.add_font("DejaVu", "B", os.path.join(_FONT_DIR, "DejaVuSans-Bold.ttf"))
        self.add_font("DejaVu", "I", os.path.join(_FONT_DIR, "DejaVuSans-Oblique.ttf"))
        self.add_font("Mono", "", os.path.join(_FONT_DIR, "DejaVuSansMono.ttf"))
        self.set_auto_page_break(True, margin=20)
        self.set_margins(15, 18, 15)
        self.set_text_color(*PDF_TEXTE)
        self.set_title(f"Note de calcul — {infos.projet or APP_NOM}")
        self.set_author(infos.auteur or APP_NOM)
        self.set_creator(APP_NOM)
        self._page_garde = True
        self.modules: list[ModuleRapport] = []
        self.page_vierge = False

    # ------------------------------------------------------------ en-tête / pied
    def header(self):
        if self._page_garde:
            return
        self.set_font("DejaVu", "B", 8)
        self.set_text_color(*PDF_MARINE)
        self.set_xy(15, 8)
        self.cell(90, 5, f"{APP_NOM} — NOTE DE CALCUL")
        self.set_font("DejaVu", "", 8)
        self.set_text_color(*PDF_TEXTE)
        droite = " — ".join(x for x in (self.infos.projet, self.infos.reference) if x) or "Note de calcul"
        self.cell(90, 5, droite, align="R")
        self.set_draw_color(*PDF_MARINE)
        self.set_line_width(0.5)
        self.line(15, 14, 195, 14)
        self.set_y(18)

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*PDF_BORDURE)
        self.set_line_width(0.2)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(1.5)
        self.set_font("DejaVu", "", 7.5)
        self.set_text_color(*PDF_TEXTE)
        self.cell(130, 4.5, f"{APP_NOM} — {datetime.now():%d/%m/%Y} — Contact : {CONTACT_EMAIL}")
        self.set_font("DejaVu", "B", 8)
        self.cell(50, 4.5, f"Page {self.page_no()} / {{nb}}", align="R")
        self.set_text_color(*PDF_TEXTE)

    # ---------------------------------------------------------------- briques
    def bandeau(self, texte: str, niveau: int = 1, reserve: float = 22.0):
        """Titre : texte blanc sur fond marine (niveau 1 = chapitre, 2 = sous-titre).
        `reserve` : place minimale (mm) à garder sous le titre pour éviter un titre orphelin."""
        h = 9 if niveau == 1 else 7
        if self.get_y() + h + reserve > self.page_break_trigger:
            self.add_page()
        self.set_fill_color(*PDF_MARINE)
        self.set_text_color(*PDF_BLANC)
        self.set_font("DejaVu", "B", 12.5 if niveau == 1 else 10.5)
        self.set_x(15)
        self.cell(LARGEUR_UTILE, h, "  " + texte, fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*PDF_TEXTE)
        self.ln(2.5)

    def paragraphe(self, texte: str, taille: float = TAILLE_TEXTE, style: str = "", couleur=PDF_TEXTE):
        self.set_font("DejaVu", style, taille)
        self.set_text_color(*couleur)
        self.multi_cell(0, 5.2, texte, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*PDF_TEXTE)

    def tableau(self, entetes: tuple, lignes: list, largeurs: tuple | None = None, couleurs_col: dict | None = None):
        """Tableau dessiné cellule par cellule (contrôle total des couleurs et des sauts de page)."""
        n = len(entetes)
        largeurs = list(largeurs or [LARGEUR_UTILE / n] * n)
        k = LARGEUR_UTILE / sum(largeurs)
        largeurs = [w * k for w in largeurs]
        lh = 5.0

        def hauteur(valeurs, style):
            self.set_font("DejaVu", style, 9.5)
            nb = 1
            for v, w in zip(valeurs, largeurs):
                lignes_txt = self.multi_cell(w - 3, lh, str(v), dry_run=True, output="LINES")
                nb = max(nb, len(lignes_txt))
            return nb * lh + 2.4

        def ligne(valeurs, style, fond, texte, est_entete=False):
            h = hauteur(valeurs, style)
            if self.get_y() + h > self.page_break_trigger:
                self.add_page()
                if not est_entete:
                    ligne(entetes, "B", PDF_MARINE, PDF_BLANC, True)
            x0, y0 = 15.0, self.get_y()
            self.set_draw_color(*PDF_BORDURE)
            self.set_line_width(0.2)
            x = x0
            for j, (v, w) in enumerate(zip(valeurs, largeurs)):
                self.set_fill_color(*fond)
                self.rect(x, y0, w, h, style="DF")
                coul = texte
                if couleurs_col and not est_entete and j in couleurs_col:
                    coul = couleurs_col[j](v) or texte
                self.set_text_color(*coul)
                self.set_font("DejaVu", style, 9.5)
                self.set_xy(x + 1.5, y0 + 1.2)
                self.multi_cell(w - 3, lh, str(v))
                x += w
            self.set_xy(x0, y0 + h)

        # l'en-tête ne doit jamais rester seul en bas de page
        h_debut = hauteur(entetes, "B") + (hauteur(lignes[0], "") if lignes else 0)
        if self.get_y() + h_debut > self.page_break_trigger:
            self.add_page()
        ligne(entetes, "B", PDF_MARINE, PDF_BLANC, True)
        for i, lg in enumerate(lignes):
            ligne(lg, "", PDF_BLANC if i % 2 == 0 else PDF_LIGNE_PAIRE, PDF_NOIR)
        self.set_text_color(*PDF_TEXTE)
        self.ln(3)

    def etapes(self, etapes: list[str]):
        """Formules détaillées : sous-titres en gras, formules en retrait avec filet marine."""
        for e in etapes:
            txt = latex_vers_texte(e)
            if e.startswith(r"\textbf"):
                self.ln(1)
                self.set_font("DejaVu", "B", TAILLE_TEXTE)
                self.set_text_color(*PDF_MARINE)
                self.multi_cell(0, 5.4, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                self.set_text_color(*PDF_TEXTE)
            else:
                self.set_font("DejaVu", "", 9.6)
                y0 = self.get_y()
                self.set_x(21)
                self.multi_cell(174, 5.1, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                y1 = self.get_y()
                if y1 > y0:
                    self.set_draw_color(*PDF_MARINE)
                    self.set_line_width(0.6)
                    self.line(18, y0 + 0.6, 18, y1 - 0.6)
        self.ln(2)

    @staticmethod
    def hauteur_image(png: bytes, largeur: float) -> float:
        from PIL import Image
        with Image.open(io.BytesIO(png)) as im:
            return largeur * im.height / im.width

    def image_png(self, png: bytes, largeur: float, legende: str = ""):
        h = self.hauteur_image(png, largeur)
        if self.get_y() + h + 8 > self.page_break_trigger:
            self.add_page()
        x = 15 + (LARGEUR_UTILE - largeur) / 2
        y = self.get_y()
        self.image(io.BytesIO(png), x=x, y=y, w=largeur)
        self.set_draw_color(*PDF_BORDURE)
        self.set_line_width(0.2)
        self.rect(x - 1, y - 1, largeur + 2, h + 2)
        self.set_y(y + h + 2)
        if legende:
            self.set_font("DejaVu", "I", 8.8)
            self.cell(0, 5, legende, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)

    def sortie(self) -> bytes:
        return bytes(self.output())


# =============================================================================
#  Page de garde et sommaire
# =============================================================================
def _page_de_garde(pdf: NoteGlobale, modules: list[ModuleRapport], normes: list[str]):
    pdf.add_page()
    I = pdf.infos
    pdf.set_fill_color(*PDF_MARINE)
    pdf.rect(0, 0, 210, 62, "F")
    pdf.set_fill_color(230, 126, 34)                       # filet orange technique
    pdf.rect(0, 62, 210, 2.2, "F")
    pdf.set_text_color(*PDF_BLANC)
    pdf.set_xy(15, 16)
    pdf.set_font("DejaVu", "B", 11)
    pdf.cell(0, 6, APP_NOM.upper() + " — CALCUL DE STRUCTURES", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(15)
    pdf.set_font("DejaVu", "B", 26)
    pdf.cell(0, 14, "NOTE DE CALCUL", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(15)
    pdf.set_font("DejaVu", "", 12)
    pdf.cell(0, 7, "Résistance des matériaux et béton armé", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_text_color(*PDF_TEXTE)
    pdf.set_xy(15, 78)
    pdf.set_font("DejaVu", "B", 20)
    pdf.multi_cell(0, 10, I.projet or "Projet sans titre", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if I.element:
        pdf.set_font("DejaVu", "", 13)
        pdf.multi_cell(0, 7, I.element, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(6)

    pdf.bandeau("Identification du document", 2)
    pdf.tableau(("Rubrique", "Information"), [
        ("Projet / ouvrage", I.projet or "—"),
        ("Élément étudié", I.element or "—"),
        ("Maître d'ouvrage", I.maitre_ouvrage or "—"),
        ("Référence du document", I.reference or "—"),
        ("Indice", I.indice or "A"),
        ("Date d'édition", datetime.now().strftime("%d/%m/%Y à %H:%M")),
        ("Auteur / ingénieur", I.auteur or "—"),
        ("Contact", CONTACT_EMAIL),
    ], (60, 120))
    pdf.bandeau("Normes et documents de référence", 2)
    pdf.tableau(("Référence", "Domaine"), [(n.split(" | ")[0], n.split(" | ")[1]) for n in normes], (70, 110))
    pdf.set_y(max(pdf.get_y() + 4, 262))
    pdf.paragraphe("Document établi à l'aide de l'outil d'aide au calcul " + APP_NOM + ". Les résultats doivent "
                   "être vérifiés et validés par un ingénieur qualifié avant toute exécution.", 8.5, "I")
    pdf._page_garde = False


def _rendu_sommaire(pdf: NoteGlobale, outline):
    pdf.set_y(22)
    pdf.bandeau("Sommaire", 1)
    pdf.ln(2)
    for sec in outline:
        niveau = sec.level
        pdf.set_font("DejaVu", "B" if niveau == 0 else "", 11 if niveau == 0 else 10)
        pdf.set_text_color(*(PDF_MARINE if niveau == 0 else PDF_TEXTE))
        x = 15 + 8 * niveau
        pdf.set_x(x)
        titre = sec.name
        w_titre = pdf.get_string_width(titre)
        largeur = LARGEUR_UTILE - 8 * niveau - 14
        pts = "." * max(2, int((largeur - w_titre) / pdf.get_string_width(".")) - 2)
        pdf.cell(largeur, 7 if niveau == 0 else 6, f"{titre} {pts}", link=pdf.add_link(page=sec.page_number))
        pdf.cell(14, 7 if niveau == 0 else 6, str(sec.page_number), align="R",
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(*PDF_TEXTE)
    pdf.ln(6)
    pdf.bandeau("Synthèse des modules calculés", 2)
    pdf.tableau(("N°", "Module", "Résultat principal"),
                [(str(i), m.titre, m.resume) for i, m in enumerate(pdf.modules, 1)], (12, 80, 88))


# =============================================================================
#  Chapitre d'un module
# =============================================================================
def _ok_ko(v) -> tuple | None:
    if str(v).startswith("Vérifié"):
        return PDF_SUCCES
    if str(v).startswith("NON"):
        return PDF_ERREUR
    return None


def _chapitre(pdf: NoteGlobale, num: int, m: ModuleRapport):
    if pdf.page_vierge:
        pdf.page_vierge = False       # page déjà ouverte par le sommaire
    else:
        pdf.add_page()
    pdf.start_section(f"{num}. {m.titre}", level=0)
    pdf.bandeau(f"{num}. {m.titre}", 1)
    if m.normes:
        pdf.paragraphe("Référentiel : " + " ; ".join(m.normes), 9.5, "I")
        pdf.ln(1)
    s = 1
    if m.hypotheses:
        pdf.start_section(f"{num}.{s} Hypothèses et données", level=1)
        pdf.bandeau(f"{num}.{s} Hypothèses et données", 2)
        pdf.tableau(("Paramètre", "Valeur"), m.hypotheses, (75, 105))
        s += 1
    for f in m.figures[:1]:            # schéma de principe juste après les données
        pdf.image_png(f.generer(), f.largeur, f.legende)
    if m.etapes:
        pdf.start_section(f"{num}.{s} Calcul détaillé", level=1)
        pdf.bandeau(f"{num}.{s} Calcul détaillé", 2)
        pdf.etapes(m.etapes)
        s += 1
    if m.resultats:
        pdf.start_section(f"{num}.{s} Synthèse des résultats", level=1)
        pdf.bandeau(f"{num}.{s} Synthèse des résultats", 2)
        pdf.tableau(("Grandeur", "Valeur"), m.resultats, (75, 105), {1: _ok_ko})
        s += 1
    for t in m.tableaux:
        pdf.set_font("DejaVu", "B", TAILLE_TEXTE)
        pdf.cell(0, 6, t.titre, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.tableau(t.entetes, t.lignes, t.largeurs)
    if m.verifications:
        pdf.start_section(f"{num}.{s} Vérifications réglementaires", level=1)
        pdf.bandeau(f"{num}.{s} Vérifications réglementaires", 2)
        pdf.tableau(("Vérification", "Statut", "Détail"),
                    [(lib, "Vérifié" if ok else "NON vérifié", det) for lib, ok, det in m.verifications],
                    (68, 27, 85), {1: _ok_ko})
        s += 1
    if len(m.figures) > 1:
        images = [(f, f.generer()) for f in m.figures[1:]]
        h1 = pdf.hauteur_image(images[0][1], images[0][0].largeur)
        if pdf.get_y() + 9 + h1 + 10 > pdf.page_break_trigger:
            pdf.add_page()
        pdf.start_section(f"{num}.{s} Schémas et diagrammes", level=1)
        pdf.bandeau(f"{num}.{s} Schémas et diagrammes", 2, reserve=0)
        for f, png in images:
            pdf.image_png(png, f.largeur, f.legende)
    for r in m.remarques:
        pdf.paragraphe("Remarque : " + r, 9.5, "B", PDF_ERREUR)


NORMES_BASE = [
    "BAEL 91 révisé 99 | Béton armé aux états limites (France / Maghreb)",
    "NF EN 1992-1-1 (Eurocode 2) | Calcul des structures en béton",
    "Théorie des poutres (RDM) | Euler-Bernoulli, flambement d'Euler",
]


def generer_note_globale(modules: list[ModuleRapport], infos: InfosProjet) -> bytes:
    """Assemble la note de calcul unique à partir des modules fournis (dans l'ordre)."""
    if not modules:
        raise ValueError("Aucun module de calcul à inclure dans la note.")
    normes = list(NORMES_BASE)
    if any("RPA" in " ".join(m.normes) for m in modules):
        normes.append("RPA 99 version 2003 | Règles parasismiques algériennes")
    if any("Eurocode 8" in " ".join(m.normes) for m in modules):
        normes.append("NF EN 1998-1 (Eurocode 8) | Calcul des structures pour leur résistance aux séismes")
    pdf = NoteGlobale(infos)
    pdf.modules = modules
    _page_de_garde(pdf, modules, normes)
    pdf.add_page()
    pdf.insert_toc_placeholder(_rendu_sommaire, pages=1)
    pdf.page_vierge = pdf.get_y() <= 25      # fpdf2 a déjà ouvert la page suivante
    for i, m in enumerate(modules, 1):
        _chapitre(pdf, i, m)
    return pdf.sortie()
