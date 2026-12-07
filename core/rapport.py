"""
core/rapport.py
===============
Structure de données d'une « section » de la note de calcul globale.

Chaque module de calcul (sections, poutres, flambement, cadres) produit un
objet `ModuleRapport` qui est mémorisé dans `st.session_state` ; la note PDF
unique est ensuite assemblée à partir de tous les modules mémorisés.
Ce fichier ne dépend pas de Streamlit.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

# Ordre d'apparition dans la note de calcul
ORDRE = ["sections", "poutre", "flambement", "cadres"]
LIBELLES = {
    "sections": "RDM — Propriétés géométriques de section",
    "poutre": "RDM — Analyse de poutre",
    "flambement": "RDM — Flambement d'Euler",
    "cadres": "Béton armé — Armatures transversales",
}


@dataclass
class Tableau:
    titre: str
    entetes: tuple
    lignes: list
    largeurs: tuple | None = None      # en mm (somme ≤ 180)


@dataclass
class Figure:
    legende: str
    generer: Callable[[], bytes]       # rendu PNG différé (au moment du PDF)
    largeur: float = 170.0             # mm


@dataclass
class ModuleRapport:
    cle: str
    titre: str
    resume: str = ""                                   # ligne de synthèse (sommaire / barre latérale)
    normes: list = field(default_factory=list)
    hypotheses: list = field(default_factory=list)     # [(paramètre, valeur)]
    resultats: list = field(default_factory=list)      # [(grandeur, valeur)]
    tableaux: list = field(default_factory=list)       # [Tableau]
    etapes: list = field(default_factory=list)         # lignes LaTeX
    verifications: list = field(default_factory=list)  # [(libellé, ok, détail)]
    figures: list = field(default_factory=list)        # [Figure]
    remarques: list = field(default_factory=list)
    horodatage: datetime = field(default_factory=datetime.now)
