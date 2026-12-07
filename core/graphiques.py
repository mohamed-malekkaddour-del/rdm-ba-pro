"""
core/graphiques.py
==================
Figures interactives Plotly (affichage web, responsive).

Palette (une couleur = une grandeur, toujours la même) :
    effort tranchant V  -> bleu    #257de0
    moment fléchissant M -> orange #f47230
    flèche f            -> vert d'eau #00b894
"""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

C_V = "#257de0"
C_M = "#f47230"
C_F = "#00b894"
C_BETON = "#cfd6df"
C_BETON_BORD = "#6b7785"
C_ACIER = "#1f2937"
C_CRIT = "#f47230"
C_COUR = "#257de0"
C_GRILLE = "#e6eaf0"
C_TEXTE = "#334155"


def _layout(fig: go.Figure, hauteur: int = 420, titre: str | None = None) -> go.Figure:
    fig.update_layout(
        height=hauteur,
        title=dict(text=titre, x=0.01, font=dict(size=15, color=C_TEXTE)) if titre else None,
        margin=dict(l=10, r=10, t=50 if titre else 20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="white",
        font=dict(family="Inter, Segoe UI, Roboto, sans-serif", size=12, color=C_TEXTE),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        autosize=True,
    )
    fig.update_xaxes(gridcolor=C_GRILLE, zeroline=False, linecolor="#94a3b8")
    fig.update_yaxes(gridcolor=C_GRILLE, zeroline=True, zerolinecolor="#94a3b8", linecolor="#94a3b8")
    return fig


# =============================================================================
#  Sections
# =============================================================================
def fig_section(res) -> go.Figure:
    fig = go.Figure()
    if res.circle:
        D = res.circle
        t = np.linspace(0, 2 * np.pi, 200)
        fig.add_trace(go.Scatter(x=D / 2 + D / 2 * np.cos(t), y=D / 2 + D / 2 * np.sin(t), fill="toself",
                                 fillcolor=C_BETON, line=dict(color=C_BETON_BORD, width=2),
                                 name="Section", hoverinfo="skip"))
        d = getattr(res, "d_int", 0)
        if d:
            fig.add_trace(go.Scatter(x=D / 2 + d / 2 * np.cos(t), y=D / 2 + d / 2 * np.sin(t), fill="toself",
                                     fillcolor="white", line=dict(color=C_BETON_BORD, width=2),
                                     hoverinfo="skip", showlegend=False))
    else:
        for k, r in enumerate(res.rects):
            fig.add_shape(type="rect", x0=r.z0, y0=r.y0, x1=r.z0 + r.b, y1=r.y0 + r.h,
                          fillcolor=C_BETON, line=dict(color=C_BETON_BORD, width=2), layer="below")
    # Axes passant par G
    pad = 0.12 * max(res.B, res.H)
    fig.add_trace(go.Scatter(x=[-pad, res.B + pad], y=[res.yG, res.yG], mode="lines",
                             line=dict(color=C_M, dash="dash", width=1.5), name="Axe x (G)", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[res.zG, res.zG], y=[-pad, res.H + pad], mode="lines",
                             line=dict(color=C_V, dash="dash", width=1.5), name="Axe y (G)", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[res.zG], y=[res.yG], mode="markers+text", text=["G"], textposition="top right",
                             marker=dict(size=11, color=C_ACIER, line=dict(color="white", width=2)),
                             name="Centre de gravité",
                             hovertemplate=f"G (z = {res.zG:.2f} cm ; y = {res.yG:.2f} cm)<extra></extra>"))
    fig.update_xaxes(scaleanchor="y", scaleratio=1, title="z (cm)", range=[-pad, res.B + pad])
    fig.update_yaxes(title="y (cm)", range=[-pad, res.H + pad])
    _layout(fig, 430)
    fig.update_layout(hovermode="closest")
    return fig


# =============================================================================
#  Poutres
# =============================================================================
def fig_schema_poutre(type_appui, L, ponctuelles, reparties, hauteur=230) -> go.Figure:
    """Schéma mécanique de la poutre et de son chargement."""
    from core.poutres import APPUIS_SIMPLES
    fig = go.Figure()
    fig.add_shape(type="rect", x0=0, x1=L, y0=-0.05, y1=0.05, fillcolor="#475569", line=dict(width=0))
    s = 0.035 * L
    if type_appui == APPUIS_SIMPLES:
        for xa, nom in [(0, "A"), (L, "B")]:
            fig.add_trace(go.Scatter(x=[xa, xa - s, xa + s, xa], y=[-0.05, -0.35, -0.35, -0.05], fill="toself",
                                     fillcolor="#94a3b8", line=dict(color="#475569"), hoverinfo="skip",
                                     showlegend=False))
            fig.add_annotation(x=xa, y=-0.5, text=f"<b>{nom}</b>", showarrow=False)
        fig.add_shape(type="line", x0=L - 1.3 * s, x1=L + 1.3 * s, y0=-0.42, y1=-0.42, line=dict(color="#475569"))
    else:
        fig.add_shape(type="rect", x0=-0.03 * L, x1=0, y0=-0.6, y1=0.6, fillcolor="#94a3b8",
                      line=dict(color="#475569"))
        fig.add_annotation(x=-0.015 * L, y=-0.75, text="<b>A</b>", showarrow=False)
    qmax = max([abs(c.q) for c in reparties] + [1e-9])
    for c in reparties:
        hq = 0.25 + 0.35 * abs(c.q) / qmax
        fig.add_shape(type="rect", x0=c.x1, x1=c.x2, y0=0.08, y1=0.08 + hq, fillcolor="rgba(37,125,224,0.15)",
                      line=dict(color=C_V, width=1))
        for xx in np.linspace(c.x1, c.x2, max(3, int(8 * (c.x2 - c.x1) / L) + 2)):
            fig.add_annotation(x=xx, y=0.08, ax=xx, ay=0.08 + hq, xref="x", yref="y", axref="x", ayref="y",
                               showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1.2, arrowcolor=C_V, text="")
        fig.add_annotation(x=(c.x1 + c.x2) / 2, y=0.15 + hq, text=f"q = {c.q:g} kN/m", showarrow=False,
                           font=dict(color=C_TEXTE))
    for c in ponctuelles:
        fig.add_annotation(x=c.a, y=0.08, ax=c.a, ay=1.05, xref="x", yref="y", axref="x", ayref="y",
                           showarrow=True, arrowhead=2, arrowsize=1.3, arrowwidth=2.2, arrowcolor=C_M, text="")
        fig.add_annotation(x=c.a, y=1.15, text=f"P = {c.P:g} kN", showarrow=False, font=dict(color=C_TEXTE))
    fig.update_xaxes(range=[-0.08 * L, 1.08 * L], title="x (m)", showgrid=False)
    fig.update_yaxes(visible=False, range=[-0.9, 1.35])
    _layout(fig, hauteur)
    fig.update_layout(hovermode=False, plot_bgcolor="rgba(0,0,0,0)")
    return fig


def fig_diagrammes(res) -> go.Figure:
    """Diagrammes V(x), M(x) et f(x) empilés (axe x partagé)."""
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("Effort tranchant V(x) [kN]", "Moment fléchissant M(x) [kN·m]",
                                        "Déformée f(x) [mm]"))
    x = res.x
    for row, (y, c, nom, u) in enumerate([(res.V, C_V, "V", "kN"), (res.M, C_M, "M", "kN·m"),
                                          (res.f, C_F, "f", "mm")], start=1):
        rgba = "rgba(%d,%d,%d,0.15)" % tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=c, width=2), fill="tozeroy",
                                 fillcolor=rgba, name=nom,
                                 hovertemplate=f"x = %{{x:.3f}} m<br>{nom} = %{{y:.3f}} {u}<extra></extra>"),
                      row=row, col=1)
        i = int(np.argmax(np.abs(y)))
        fig.add_trace(go.Scatter(x=[x[i]], y=[y[i]], mode="markers+text",
                                 marker=dict(size=9, color=c, line=dict(color="white", width=2)),
                                 text=[f"{y[i]:.2f} {u}"], textposition="top center" if y[i] >= 0 else "bottom center",
                                 textfont=dict(color=C_TEXTE), showlegend=False, hoverinfo="skip",
                                 cliponaxis=False),
                      row=row, col=1)
    # Convention RDM : M positif vers le bas, flèche positive vers le bas
    fig.update_yaxes(autorange="reversed", row=2, col=1)
    fig.update_yaxes(autorange="reversed", row=3, col=1)
    fig.update_xaxes(title="x (m)", row=3, col=1)
    # marge de 15 % autour des valeurs extrêmes pour que les étiquettes restent lisibles
    for row, y in enumerate((res.V, res.M, res.f), start=1):
        lo, hi = float(min(y.min(), 0)), float(max(y.max(), 0))
        pad = 0.18 * max(hi - lo, 1e-9)
        rng = [lo - pad, hi + pad]
        fig.update_yaxes(range=rng[::-1] if row > 1 else rng, autorange=False, row=row, col=1)
    _layout(fig, 720)
    fig.update_layout(showlegend=False)
    return fig


# =============================================================================
#  Flambement
# =============================================================================
def fig_flambement(Ls, Pcr, L0, P0, N) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=Ls, y=Pcr, mode="lines", line=dict(color=C_V, width=2), name="P_cr (L₀)",
                             hovertemplate="L₀ = %{x:.2f} m<br>P_cr = %{y:,.1f} kN<extra></extra>"))
    if N > 0:
        fig.add_hline(y=N, line=dict(color=C_M, dash="dash", width=2),
                      annotation_text=f"N appliqué = {N:g} kN", annotation_position="top right")
    fig.add_trace(go.Scatter(x=[L0], y=[P0], mode="markers", marker=dict(size=11, color=C_ACIER,
                             line=dict(color="white", width=2)), name="Poteau étudié",
                             hovertemplate="L₀ = %{x:.2f} m<br>P_cr = %{y:,.1f} kN<extra></extra>"))
    fig.update_yaxes(title="P_cr (kN)", range=[0, 1.15 * max(max(Pcr), N)])
    fig.update_xaxes(title="Longueur libre L₀ (m)")
    _layout(fig, 400)
    fig.update_layout(hovermode="closest")
    return fig


def fig_deformee_flambement(condition: str) -> go.Figure:
    """Allure du 1er mode de flambement selon les conditions d'appui."""
    y = np.linspace(0, 1, 200)
    modes = {
        "Articulé – Articulé": np.sin(np.pi * y),
        "Encastré – Libre": 1 - np.cos(np.pi * y / 2),
        # encastré en pied (y = 0), articulé en tête : tan(k) = k, k = 4,4934
        "Encastré – Articulé": np.sin(4.4934 * (1 - y)) - 4.4934 * (1 - y) * np.cos(4.4934),
        "Encastré – Encastré": 1 - np.cos(2 * np.pi * y),
    }
    w = modes[condition]
    w = 0.25 * w / np.max(np.abs(w))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.zeros_like(y), y=y, mode="lines", line=dict(color="#94a3b8", dash="dot"),
                             name="Position initiale", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=w, y=y, mode="lines", line=dict(color=C_V, width=3), name="Mode 1",
                             hoverinfo="skip"))
    fig.add_annotation(x=0, y=1.0, ax=0, ay=-40, text="N", showarrow=True, arrowhead=2, arrowcolor=C_M,
                       arrowwidth=2, font=dict(color=C_M, size=14))
    fig.update_xaxes(visible=False, range=[-0.45, 0.45])
    fig.update_yaxes(visible=False, range=[-0.08, 1.2], scaleanchor="x", scaleratio=1)
    _layout(fig, 360)
    fig.update_layout(hovermode=False, plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    return fig


# =============================================================================
#  Béton armé : plan de ferraillage
# =============================================================================
def fig_ferraillage(R) -> go.Figure:
    """Élévation de la poutre avec la position exacte de chaque cadre."""
    D = R.donnees
    L = D.L * 100
    h = D.h
    c = D.enrobage
    a_pot = max(25.0, D.b)                      # largeur des poteaux dessinés
    fig = go.Figure()
    # Poteaux
    for x0 in (-a_pot, L):
        fig.add_shape(type="rect", x0=x0, x1=x0 + a_pot, y0=-0.9 * h, y1=1.6 * h, fillcolor="#e2e8f0",
                      line=dict(color="#94a3b8", width=1.5), layer="below")
    fig.add_annotation(x=-a_pot / 2, y=1.5 * h, text="Poteau", showarrow=False, font=dict(size=11))
    fig.add_annotation(x=L + a_pot / 2, y=1.5 * h, text="Poteau", showarrow=False, font=dict(size=11))
    # Poutre
    fig.add_shape(type="rect", x0=0, x1=L, y0=0, y1=h, fillcolor="#f1f5f9", line=dict(color=C_BETON_BORD, width=2),
                  layer="below")
    # Zones critiques
    if D.sismique and R.l_critique:
        for x0, x1 in [(0, R.l_critique), (L - R.l_critique, L)]:
            fig.add_shape(type="rect", x0=x0, x1=x1, y0=0, y1=h, fillcolor="rgba(244,114,48,0.13)",
                          line=dict(width=0), layer="below")
            fig.add_annotation(x=(x0 + x1) / 2, y=-0.28 * h, text=f"Zone critique<br>{R.l_critique:.0f} cm",
                               showarrow=False, font=dict(size=11, color="#9a3412"))
    # Aciers longitudinaux
    for y in (c, h - c):
        fig.add_shape(type="line", x0=-0.6 * a_pot, x1=L + 0.6 * a_pot, y0=y, y1=y,
                      line=dict(color=C_ACIER, width=3))
    # Cadres
    for zone, col, nom in [("critique", C_CRIT, "Cadres – zone critique"), ("courante", C_COUR, "Cadres – zone courante")]:
        xs, ys = [], []
        for p, z in zip(R.positions, R.zones):
            if z == zone:
                xs += [p, p, None]
                ys += [c * 0.6, h - c * 0.6, None]
        if xs:
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=col, width=2.2), name=nom,
                                     hoverinfo="skip"))
    # Points de survol (position exacte)
    esp = [None] + [R.positions[i] - R.positions[i - 1] for i in range(1, len(R.positions))]
    fig.add_trace(go.Scatter(
        x=R.positions, y=[h / 2] * len(R.positions), mode="markers",
        marker=dict(size=14, color="rgba(0,0,0,0)"), showlegend=False,
        customdata=[[i + 1, (e if e is not None else 0.0), z] for i, (e, z) in enumerate(zip(esp, R.zones))],
        hovertemplate="Cadre n°%{customdata[0]}<br>x = %{x:.1f} cm du nu gauche<br>"
                      "espacement précédent = %{customdata[1]:.1f} cm<br>zone %{customdata[2]}<extra></extra>"))
    # Cotes
    fig.add_annotation(x=L / 2, y=1.22 * h, text=f"L = {L:.0f} cm  —  {R.n_total} cadres Ø{D.phi_t}",
                       showarrow=False, font=dict(size=13, color=C_TEXTE))
    fig.add_shape(type="line", x0=0, x1=L, y0=1.1 * h, y1=1.1 * h, line=dict(color="#64748b", width=1))
    for xx in (0, L):
        fig.add_shape(type="line", x0=xx, x1=xx, y0=1.04 * h, y1=1.16 * h, line=dict(color="#64748b", width=1))
    if R.positions:
        fig.add_annotation(x=R.positions[0], y=-0.62 * h, text=f"1er cadre<br>à {R.positions[0]:.1f} cm",
                           showarrow=True, ax=0, ay=-0.0, font=dict(size=10))
    fig.update_xaxes(range=[-1.15 * a_pot, L + 1.15 * a_pot], title="Position (cm) depuis le nu de l'appui gauche",
                     showgrid=False, zeroline=False)
    fig.update_yaxes(visible=False, range=[-0.95 * h, 1.65 * h])
    _layout(fig, 380)
    fig.update_layout(hovermode="closest", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def fig_coupe(R) -> go.Figure:
    """Coupe transversale de la poutre (cadre + épingle / cadre intérieur)."""
    D = R.donnees
    b, h, c = D.b, D.h, D.enrobage
    phi = D.phi_t / 10
    fig = go.Figure()
    fig.add_shape(type="rect", x0=0, x1=b, y0=0, y1=h, fillcolor=C_BETON, line=dict(color=C_BETON_BORD, width=2))
    x0, x1, y0, y1 = c + phi / 2, b - c - phi / 2, c + phi / 2, h - c - phi / 2
    fig.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1, line=dict(color=C_COUR, width=3))
    # crochets 135°
    for dx in (0, 1):
        fig.add_shape(type="line", x0=x0 + 1 + dx, y0=y1, x1=x0 + 4 + dx, y1=y1 - 3, line=dict(color=C_COUR, width=3))
    if D.n_brins == 3:
        fig.add_shape(type="line", x0=b / 2, x1=b / 2, y0=y0, y1=y1, line=dict(color=C_CRIT, width=3))
    elif D.n_brins == 4:
        w = (x1 - x0) / 3
        fig.add_shape(type="rect", x0=b / 2 - w / 2, x1=b / 2 + w / 2, y0=y0, y1=y1,
                      line=dict(color=C_CRIT, width=3))
    # Barres longitudinales
    r = D.phi_l / 20
    nb = 3 if b >= 25 else 2
    xs = np.linspace(x0 + phi / 2 + r, x1 - phi / 2 - r, nb)
    for y in (y0 + phi / 2 + r, y1 - phi / 2 - r):
        for x in xs:
            fig.add_shape(type="circle", x0=x - r, x1=x + r, y0=y - r, y1=y + r, fillcolor=C_ACIER,
                          line=dict(color=C_ACIER))
    fig.add_annotation(x=b / 2, y=-0.08 * h, text=f"b = {b:g} cm", showarrow=False)
    fig.add_annotation(x=b + 0.1 * b, y=h / 2, text=f"h = {h:g} cm", showarrow=False, textangle=-90)
    fig.update_xaxes(visible=False, range=[-0.15 * b, 1.25 * b], scaleanchor="y", scaleratio=1)
    fig.update_yaxes(visible=False, range=[-0.15 * h, 1.05 * h])
    _layout(fig, 380)
    fig.update_layout(hovermode=False, plot_bgcolor="rgba(0,0,0,0)")
    return fig


def fig_espacements(R, espacement_requis) -> go.Figure:
    """Espacements disposés vs espacements requis le long de la poutre."""
    D = R.donnees
    L = D.L * 100
    xs = np.linspace(0, L, 300)
    req = [espacement_requis(R, x) for x in xs]
    pos = R.positions
    xm = [(pos[i] + pos[i - 1]) / 2 for i in range(1, len(pos))]
    sp = [pos[i] - pos[i - 1] for i in range(1, len(pos))]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=req, mode="lines", line=dict(color=C_M, width=2),
                             name="Espacement requis S_t(x)",
                             hovertemplate="x = %{x:.0f} cm<br>S_t requis = %{y:.1f} cm<extra></extra>"))
    fig.add_trace(go.Scatter(x=xm, y=sp, mode="lines+markers", line=dict(color=C_V, width=2, shape="hvh"),
                             marker=dict(size=8, color=C_V, line=dict(color="white", width=2)),
                             name="Espacement disposé",
                             hovertemplate="x = %{x:.0f} cm<br>espacement = %{y:.1f} cm<extra></extra>"))
    fig.update_xaxes(title="Position (cm)")
    fig.update_yaxes(title="Espacement (cm)", rangemode="tozero")
    _layout(fig, 340)
    fig.update_layout(hovermode="closest")
    return fig
