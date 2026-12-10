# 🏗️ RDM & BA Pro — Aide au calcul RDM et Béton Armé

Application web 100 % Python (Streamlit) d'aide au calcul en **Résistance des Matériaux**
et **Béton Armé** (BAEL 91 révisé 99 / Eurocode 2), responsive PC · tablette · smartphone.

## Installation et lancement

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Pour un accès depuis un smartphone sur le même réseau Wi-Fi :
`streamlit run app.py --server.address 0.0.0.0`, puis ouvrir `http://<IP-du-PC>:8501`.

## Architecture

```
rdm-ba-pro/
├── app.py                    # Point d'entrée : configuration, navigation, en-tête, pied de page
├── requirements.txt
├── .streamlit/config.toml    # Thème (bleu acier #1B365D, fond #F4F6F9), barre d'outils minimale
├── core/                     # Calculs et rendus, indépendants de l'interface
│   ├── theme.py              # Charte graphique unique (écran, graphiques, PDF)
│   ├── sections.py           # A, G, Ix, Iy, W, i : rectangle, cercle/tube, T, I (Huygens)
│   ├── poutres.py            # Réactions, V(x), M(x) par tronçons, déformée (SciPy)
│   ├── flambement.py         # Euler : Pcr, Lf = K·L0, σcr, élancement
│   ├── ba_armatures.py       # Cadres : BAEL / EC2, Caquot, RPA 99/2003 / EC8, métré
│   ├── graphiques.py         # Figures Plotly (écran) — grille millimétrée
│   ├── graphiques_mpl.py     # Figures Matplotlib haute résolution pour le PDF (fond blanc, couleurs sombres)
│   ├── rapport.py            # Structure d'un chapitre de note (ModuleRapport)
│   ├── constructeurs.py      # Résultats d'un module -> chapitre de note
│   └── pdf_export.py         # Note de calcul globale unique (fpdf2) : garde, sommaire, chapitres
└── views/                    # Interface Streamlit
    ├── ui.py                 # CSS responsive, navigation, hero, sections, cartes, note globale
    ├── accueil.py            # Tableau de bord
    ├── rdm.py                # Module 1 : Sections / Poutres / Flambement
    ├── beton_arme.py         # Module 2 : Cadres et étriers
    └── contact.py            # Module 3 : Contact / signalement (lien mailto pré-rempli)
```

## Note de calcul globale

Chaque module calculé est **mémorisé automatiquement** dans `st.session_state`.
La section « Note de calcul globale », en bas de chaque page de calcul, liste les modules
mémorisés (cases à cocher pour les inclure ou non), l'identification du projet et le bouton
**« Générer la Note de Calcul Globale (PDF) »**. Le PDF contient : page de garde
(projet, date, normes, contact), sommaire paginé et cliquable, un chapitre par module
(hypothèses, calcul détaillé, synthèse, vérifications, schémas) et un pied de page numéroté.

## Hypothèses principales

* **Poutres** : un ou plusieurs appuis au choix (appui simple, articulation, encastrement), isostatiques ou hyperstatiques (méthode des déplacements), porte-à-faux, charges ponctuelles et réparties
  partielles. Convention : M > 0 fibre inférieure tendue, flèche positive vers le bas.
* **Cadres (BAEL)** : armatures droites (α = 90°), k = 1, d = 0,9 h ;
  St ≤ min(0,9 d ; 40 cm) et At·fe/(b0·St) ≥ 0,4 MPa.
* **Cadres (EC2)** : bielles d'inclinaison variable, cot θ ∈ [1 ; 2,5], z = 0,9 d,
  s ≤ 0,75 d, ρw,min = 0,08 √fck / fyk.
* **Caquot** : suite 7-8-9-10-11-13-16-20-25-35-40 cm, chaque espacement répété
  n = ⌈L/2⌉ fois, 1er cadre à St0/2, répartition symétrique ; valable pour une poutre de
  section constante sous charge uniforme.
* **Zone sismique** : RPA 99 v2003 (l' = 2h ; St ≤ min(h/4 ; 12 Øl) ; h/2 en zone courante)
  ou EC8 DCM (lcr = hw ; s ≤ min(hw/4 ; 24 Øt ; 225 mm ; 8 Øl)) ; 1er cadre à 5 cm du nu.
* **Métré** : longueur développée à l'axe du cadre + 2 crochets à 135°
  (10 Ø ≥ 7 cm en zone sismique, 5 Ø ≥ 5 cm sinon), masse 0,006165·Ø² kg/m.

> ⚠️ Outil d'aide au calcul : les résultats doivent être vérifiés par un ingénieur qualifié.

## Contact

Signalement de bug / suggestion : **mohamed-malek.kaddour@enis.tn**

## Exemples

* `docs/exemple_note_de_calcul.pdf` : note de calcul globale générée (4 modules).
* `docs/apercu_beton_arme.png` : aperçu de l'interface (module Béton armé, zone sismique).
