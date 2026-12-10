"""
core/graphiques.py
==================
Figures interactives Plotly pour l'écran (responsive).

Style « papier ingénieur » : fond blanc, cadre noir, grille millimétrée
(grille principale + grille secondaire), couleurs sombres et saturées :
    V -> bleu foncé, M -> rouge brique, f -> vert foncé, critique -> orange.
"""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from core.theme import (ACCENT, C_ACIER, C_CADRE, C_CRITIQUE, C_F, C_M, C_V, GRILLE_MAJ, GRILLE_MIN,
                        PRIMAIRE, TEXTE, TEXTE_2, rgba)

POLICE = "Inter, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
C_BETON_BORD = "#374151"
C_HACHURE = "#6B7280"


def _axes_millimetres(fig: go.Figure, **sel):
    """Grille millimétrée : traits principaux + 5 subdivisions, cadre noir."""
    commun = dict(showgrid=True, gridcolor=GRILLE_MAJ, gridwidth=1, showline=True, linecolor="#CBD5E1",
                  linewidth=1, mirror=False, ticks="outside", tickcolor="#CBD5E1", ticklen=4,
                  minor=dict(showgrid=True, gridcolor=GRILLE_MIN, gridwidth=0.5, nticks=5),
                  zeroline=False, tickfont=dict(color=TEXTE, size=11),
                  title_font=dict(color=TEXTE, size=12))
    fig.update_xaxes(**commun, **sel)
    fig.update_yaxes(**commun, **sel)


def _layout(fig: go.Figure, hauteur: int = 420, millimetre: bool = True) -> go.Figure:
    fig.update_layout(
        height=hauteur,
        margin=dict(l=8, r=12, t=36, b=8),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family=POLICE, size=12, color=TEXTE),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="white", bordercolor=PRIMAIRE, font=dict(color=TEXTE, family=POLICE)),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, font=dict(size=11)),
        autosize=True,
    )
    if millimetre:
        _axes_millimetres(fig)
    return fig


def _schema(fig: go.Figure, hauteur: int) -> go.Figure:
    """Mise en page des schémas (sans grille)."""
    _layout(fig, hauteur, millimetre=False)
    fig.update_layout(hovermode=False)
    return fig


# =============================================================================
#  Sections
# =============================================================================
def fig_section(res) -> go.Figure:
    fig = go.Figure()
    if res.circle:
        D = res.circle
        t = np.linspace(0, 2 * np.pi, 240)
        fig.add_trace(go.Scatter(x=D / 2 + D / 2 * np.cos(t), y=D / 2 + D / 2 * np.sin(t), fill="toself",
                                 fillcolor=rgba(PRIMAIRE, 0.10), line=dict(color=C_BETON_BORD, width=2),
                                 name="Section", hoverinfo="skip"))
        d = getattr(res, "d_int", 0)
        if d:
            fig.add_trace(go.Scatter(x=D / 2 + d / 2 * np.cos(t), y=D / 2 + d / 2 * np.sin(t), fill="toself",
                                     fillcolor="white", line=dict(color=C_BETON_BORD, width=2),
                                     hoverinfo="skip", showlegend=False))
    else:
        for r in res.rects:
            fig.add_shape(type="rect", x0=r.z0, y0=r.y0, x1=r.z0 + r.b, y1=r.y0 + r.h, layer="below",
                          fillcolor=rgba(PRIMAIRE, 0.10), line=dict(color=C_BETON_BORD, width=2))
    pad = 0.12 * max(res.B, res.H)
    fig.add_trace(go.Scatter(x=[-pad, res.B + pad], y=[res.yG, res.yG], mode="lines",
                             line=dict(color=C_M, dash="dashdot", width=1.4), name="Axe x (G)", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[res.zG, res.zG], y=[-pad, res.H + pad], mode="lines",
                             line=dict(color=C_V, dash="dashdot", width=1.4), name="Axe y (G)", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[res.zG], y=[res.yG], mode="markers+text", text=["G"], textposition="top right",
                             textfont=dict(color=TEXTE, size=13), marker=dict(size=10, color=ACCENT,
                             line=dict(color="white", width=2)), name="Centre de gravité",
                             hovertemplate=f"G : z = {res.zG:.2f} cm ; y = {res.yG:.2f} cm<extra></extra>"))
    _layout(fig, 440)
    # échelle 1:1 sans élargir les plages : le tracé se contracte dans son domaine
    fig.update_xaxes(scaleanchor="y", scaleratio=1, constrain="domain", title="z (cm)", range=[-pad, res.B + pad])
    fig.update_yaxes(constrain="domain", title="y (cm)", range=[-pad, res.H + pad])
    fig.update_layout(hovermode="closest", legend=dict(orientation="h", y=-0.18, yanchor="top", x=0))
    return fig


# =============================================================================
#  Poutres
# =============================================================================
def fig_schema_poutre(appuis, L, ponctuelles, reparties, hauteur=250) -> go.Figure:
    """Schéma mécanique : poutre, appuis (simple, articulation, encastrement) et charges."""
    from core.poutres import APPUI_SIMPLE, ENCASTREMENT
    fig = go.Figure()
    fig.add_shape(type="rect", x0=0, x1=L, y0=-0.05, y1=0.05, fillcolor=PRIMAIRE, line=dict(width=0))
    s = 0.03 * L
    trait = dict(color=TEXTE, width=1.5)
    for ap in appuis:
        xa = ap.x
        if ap.type == ENCASTREMENT:
            if xa <= 1e-9 or xa >= L - 1e-9:                     # mur à l'extrémité
                x0, x1 = (-0.03 * L, 0) if xa <= 1e-9 else (L, L + 0.03 * L)
                fig.add_shape(type="rect", x0=x0, x1=x1, y0=-0.6, y1=0.6, fillcolor="#CBD5E1", line=trait)
                for k in range(7):
                    yy = -0.6 + k * 0.2
                    fig.add_shape(type="line", x0=x0, x1=x1, y0=yy, y1=yy + 0.15, line=dict(color=TEXTE, width=1))
            else:                                                  # encastrement intermédiaire
                fig.add_shape(type="rect", x0=xa - 0.6 * s, x1=xa + 0.6 * s, y0=-0.55, y1=-0.05,
                              fillcolor="#CBD5E1", line=trait)
            fig.add_annotation(x=xa, y=-0.78, text=f"<b>{ap.nom}</b>", showarrow=False, font=dict(color=TEXTE))
            continue
        fig.add_trace(go.Scatter(x=[xa, xa - s, xa + s, xa], y=[-0.05, -0.33, -0.33, -0.05], fill="toself",
                                 fillcolor="white", line=trait, hoverinfo="skip", showlegend=False))
        if ap.type == APPUI_SIMPLE:                                # rouleaux + ligne de roulement
            fig.add_trace(go.Scatter(x=[xa - 0.55 * s, xa + 0.55 * s], y=[-0.39, -0.39], mode="markers",
                                     marker=dict(size=7, color="white", line=dict(color=TEXTE, width=1.4)),
                                     hoverinfo="skip", showlegend=False))
            fig.add_shape(type="line", x0=xa - 1.4 * s, x1=xa + 1.4 * s, y0=-0.46, y1=-0.46, line=trait)
        else:                                                      # articulation : sol hachuré
            fig.add_shape(type="line", x0=xa - 1.4 * s, x1=xa + 1.4 * s, y0=-0.33, y1=-0.33, line=trait)
            for k in range(6):
                xx = xa - 1.3 * s + k * 0.5 * s
                fig.add_shape(type="line", x0=xx, x1=xx - 0.35 * s, y0=-0.33, y1=-0.45,
                              line=dict(color=TEXTE, width=1))
        fig.add_annotation(x=xa, y=-0.62, text=f"<b>{ap.nom}</b>", showarrow=False, font=dict(color=TEXTE))
    qmax = max([abs(c.q) for c in reparties] + [1e-9])
    for c in reparties:
        hq = 0.25 + 0.35 * abs(c.q) / qmax
        fig.add_shape(type="rect", x0=c.x1, x1=c.x2, y0=0.08, y1=0.08 + hq, fillcolor=rgba(C_V, 0.08),
                      line=dict(color=C_V, width=1))
        for xx in np.linspace(c.x1, c.x2, max(3, int(8 * (c.x2 - c.x1) / L) + 2)):
            fig.add_annotation(x=xx, y=0.08, ax=xx, ay=0.08 + hq, xref="x", yref="y", axref="x", ayref="y",
                               showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1.2, arrowcolor=C_V, text="")
        fig.add_annotation(x=(c.x1 + c.x2) / 2, y=0.17 + hq, text=f"q = {c.q:g} kN/m", showarrow=False,
                           font=dict(color=TEXTE))
    for c in ponctuelles:
        fig.add_annotation(x=c.a, y=0.08, ax=c.a, ay=1.05, xref="x", yref="y", axref="x", ayref="y",
                           showarrow=True, arrowhead=2, arrowsize=1.3, arrowwidth=2.2, arrowcolor=ACCENT, text="")
        fig.add_annotation(x=c.a, y=1.16, text=f"P = {c.P:g} kN", showarrow=False, font=dict(color=TEXTE))
    _schema(fig, hauteur)
    fig.update_xaxes(range=[-0.08 * L, 1.08 * L], title="x (m)", showgrid=False, showline=True,
                     linecolor=TEXTE, ticks="outside")
    fig.update_yaxes(visible=False, range=[-0.95, 1.35])
    return fig


def fig_diagrammes(res) -> go.Figure:
    """V(x), M(x) et f(x) empilés, axe x partagé, grille millimétrée."""
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.075,
                        subplot_titles=("Effort tranchant V(x) [kN]", "Moment fléchissant M(x) [kN·m]",
                                        "Déformée f(x) [mm]"))
    x = res.x
    for row, (y, c, nom, u) in enumerate([(res.V, C_V, "V", "kN"), (res.M, C_M, "M", "kN·m"),
                                          (res.f, C_F, "f", "mm")], start=1):
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=c, width=2.2), fill="tozeroy",
                                 fillcolor=rgba(c, 0.10), name=nom,
                                 hovertemplate=f"x = %{{x:.3f}} m<br>{nom} = %{{y:.3f}} {u}<extra></extra>"),
                      row=row, col=1)
        i = int(np.argmax(np.abs(y)))
        fig.add_trace(go.Scatter(x=[x[i]], y=[y[i]], mode="markers+text", cliponaxis=False,
                                 marker=dict(size=9, color=ACCENT, line=dict(color="white", width=2)),
                                 text=[f"<b>{y[i]:.2f} {u}</b>"],
                                 textposition="top center" if (y[i] >= 0) == (row == 1) else "bottom center",
                                 textfont=dict(color=TEXTE), showlegend=False, hoverinfo="skip"),
                      row=row, col=1)
    _layout(fig, 760)
    for row, y in enumerate((res.V, res.M, res.f), start=1):
        lo, hi = float(min(y.min(), 0)), float(max(y.max(), 0))
        pad = 0.2 * max(hi - lo, 1e-9)
        rng = [lo - pad, hi + pad]
        # Convention RDM : M et f positifs tracés vers le bas
        fig.update_yaxes(range=rng[::-1] if row > 1 else rng, autorange=False, row=row, col=1,
                         zeroline=True, zerolinecolor="#1E1B4B", zerolinewidth=1.2)
    fig.update_xaxes(title="x (m)", row=3, col=1)
    for ann in fig.layout.annotations:
        ann.font = dict(color="#0F172A", size=14, family=POLICE)
    fig.update_layout(showlegend=False, margin=dict(t=30))
    return fig


# =============================================================================
#  Flambement
# =============================================================================
def fig_flambement(Ls, Pcr, L0, P0, N) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=Ls, y=Pcr, mode="lines", line=dict(color=C_V, width=2.2), name="P_cr(L₀)",
                             hovertemplate="L₀ = %{x:.2f} m<br>P_cr = %{y:,.1f} kN<extra></extra>"))
    if N > 0:
        fig.add_trace(go.Scatter(x=[min(Ls), max(Ls)], y=[N, N], mode="lines", name=f"N = {N:g} kN",
                                 line=dict(color=ACCENT, dash="dash", width=2), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[L0], y=[P0], mode="markers", name="Poteau étudié",
                             marker=dict(size=11, color=C_M, line=dict(color="white", width=2)),
                             hovertemplate="L₀ = %{x:.2f} m<br>P_cr = %{y:,.1f} kN<extra></extra>"))
    _layout(fig, 400)
    fig.update_yaxes(title="P_cr (kN)", range=[0, 1.12 * max(max(Pcr), N)])
    fig.update_xaxes(title="Longueur libre L₀ (m)")
    fig.update_layout(hovermode="closest")
    return fig


MODES = {
    "Articulé – Articulé": lambda y: np.sin(np.pi * y),
    "Encastré – Libre": lambda y: 1 - np.cos(np.pi * y / 2),
    # encastré en pied (y = 0), articulé en tête : tan(k) = k, k = 4,4934
    "Encastré – Articulé": lambda y: np.sin(4.4934 * (1 - y)) - 4.4934 * (1 - y) * np.cos(4.4934),
    "Encastré – Encastré": lambda y: 1 - np.cos(2 * np.pi * y),
}


def fig_deformee_flambement(condition: str) -> go.Figure:
    y = np.linspace(0, 1, 200)
    w = MODES[condition](y)
    w = 0.25 * w / np.max(np.abs(w))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.zeros_like(y), y=y, mode="lines", line=dict(color=TEXTE_2, dash="dot"),
                             hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=w, y=y, mode="lines", line=dict(color=C_V, width=3), hoverinfo="skip"))
    fig.add_annotation(x=0, y=1.0, ax=0, ay=-40, text="N", showarrow=True, arrowhead=2, arrowcolor=ACCENT,
                       arrowwidth=2, font=dict(color=ACCENT, size=14))
    _schema(fig, 360)
    fig.update_xaxes(visible=False, range=[-0.45, 0.45])
    fig.update_yaxes(visible=False, range=[-0.08, 1.2], scaleanchor="x", scaleratio=1)
    fig.update_layout(showlegend=False)
    return fig


# =============================================================================
#  Béton armé
# =============================================================================
def fig_ferraillage(R) -> go.Figure:
    """Élévation de la poutre : position exacte de chaque cadre."""
    D = R.donnees
    L, h, c = D.L * 100, D.h, D.enrobage
    a_pot = max(25.0, D.b)
    fig = go.Figure()
    for x0 in (-a_pot, L):
        fig.add_shape(type="rect", x0=x0, x1=x0 + a_pot, y0=-0.9 * h, y1=1.6 * h, fillcolor="#E5E7EB",
                      line=dict(color="#6B7280", width=1.2), layer="below")
        fig.add_annotation(x=x0 + a_pot / 2, y=1.5 * h, text="Poteau", showarrow=False,
                           font=dict(size=11, color=TEXTE_2))
    fig.add_shape(type="rect", x0=0, x1=L, y0=0, y1=h, fillcolor="white", line=dict(color=C_BETON_BORD, width=2),
                  layer="below")
    if D.sismique and R.l_critique:
        for x0, x1 in [(0, R.l_critique), (L - R.l_critique, L)]:
            fig.add_shape(type="rect", x0=x0, x1=x1, y0=0, y1=h, fillcolor=rgba(ACCENT, 0.14),
                          line=dict(width=0), layer="below")
            fig.add_annotation(x=(x0 + x1) / 2, y=-0.3 * h, text=f"Zone critique<br>{R.l_critique:.0f} cm",
                               showarrow=False, font=dict(size=11, color=C_CRITIQUE))
    for y in (c, h - c):
        fig.add_shape(type="line", x0=-0.6 * a_pot, x1=L + 0.6 * a_pot, y0=y, y1=y,
                      line=dict(color=C_ACIER, width=3))
    for zone, col, nom in [("critique", C_CRITIQUE, "Cadres — zone critique"),
                           ("courante", C_CADRE, "Cadres — zone courante")]:
        xs, ys = [], []
        for p, z in zip(R.positions, R.zones):
            if z == zone:
                xs += [p, p, None]
                ys += [c * 0.6, h - c * 0.6, None]
        if xs:
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=col, width=2.2), name=nom,
                                     hoverinfo="skip"))
    esp = [0.0] + [R.positions[i] - R.positions[i - 1] for i in range(1, len(R.positions))]
    fig.add_trace(go.Scatter(
        x=R.positions, y=[h / 2] * len(R.positions), mode="markers", marker=dict(size=14, color="rgba(0,0,0,0)"),
        showlegend=False, customdata=[[i + 1, e, z] for i, (e, z) in enumerate(zip(esp, R.zones))],
        hovertemplate="Cadre n° %{customdata[0]}<br>x = %{x:.1f} cm du nu gauche<br>"
                      "espacement précédent : %{customdata[1]:.1f} cm<br>zone %{customdata[2]}<extra></extra>"))
    fig.add_shape(type="line", x0=0, x1=L, y0=1.1 * h, y1=1.1 * h, line=dict(color=TEXTE, width=1))
    for xx in (0, L):
        fig.add_shape(type="line", x0=xx, x1=xx, y0=1.03 * h, y1=1.17 * h, line=dict(color=TEXTE, width=1))
    fig.add_annotation(x=L / 2, y=1.24 * h, text=f"L = {L:.0f} cm  —  {R.n_total} cadres Ø{D.phi_t}",
                       showarrow=False, font=dict(size=13, color=TEXTE))
    _schema(fig, 380)
    fig.update_xaxes(range=[-1.15 * a_pot, L + 1.15 * a_pot], title="Position (cm) depuis le nu de l'appui gauche",
                     showgrid=False, showline=True, linecolor=TEXTE, ticks="outside")
    fig.update_yaxes(visible=False, range=[-0.95 * h, 1.65 * h])
    fig.update_layout(hovermode="closest")
    return fig


def fig_coupe(R) -> go.Figure:
    D = R.donnees
    b, h, c = D.b, D.h, D.enrobage
    phi = D.phi_t / 10
    fig = go.Figure()
    fig.add_shape(type="rect", x0=0, x1=b, y0=0, y1=h, fillcolor=rgba(PRIMAIRE, 0.07),
                  line=dict(color=C_BETON_BORD, width=2))
    x0, x1, y0, y1 = c + phi / 2, b - c - phi / 2, c + phi / 2, h - c - phi / 2
    fig.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1, line=dict(color=C_CADRE, width=3))
    for dx in (0, 1):
        fig.add_shape(type="line", x0=x0 + 1 + dx, y0=y1, x1=x0 + 4 + dx, y1=y1 - 3, line=dict(color=C_CADRE, width=3))
    if D.n_brins == 3:
        fig.add_shape(type="line", x0=b / 2, x1=b / 2, y0=y0, y1=y1, line=dict(color=C_CRITIQUE, width=3))
    elif D.n_brins == 4:
        w = (x1 - x0) / 3
        fig.add_shape(type="rect", x0=b / 2 - w / 2, x1=b / 2 + w / 2, y0=y0, y1=y1,
                      line=dict(color=C_CRITIQUE, width=3))
    r = D.phi_l / 20
    xs = np.linspace(x0 + phi / 2 + r, x1 - phi / 2 - r, 3 if b >= 25 else 2)
    for y in (y0 + phi / 2 + r, y1 - phi / 2 - r):
        for x in xs:
            fig.add_shape(type="circle", x0=x - r, x1=x + r, y0=y - r, y1=y + r, fillcolor=C_ACIER,
                          line=dict(color=C_ACIER))
    fig.add_annotation(x=b / 2, y=-0.08 * h, text=f"b = {b:g} cm", showarrow=False, font=dict(color=TEXTE))
    fig.add_annotation(x=1.12 * b, y=h / 2, text=f"h = {h:g} cm", showarrow=False, textangle=-90,
                       font=dict(color=TEXTE))
    _schema(fig, 380)
    fig.update_xaxes(visible=False, range=[-0.15 * b, 1.25 * b], scaleanchor="y", scaleratio=1)
    fig.update_yaxes(visible=False, range=[-0.15 * h, 1.05 * h])
    return fig


def fig_espacements(R, espacement_requis) -> go.Figure:
    D = R.donnees
    L = D.L * 100
    xs = np.linspace(0, L, 300)
    req = [espacement_requis(R, x) for x in xs]
    pos = R.positions
    xm = [(pos[i] + pos[i - 1]) / 2 for i in range(1, len(pos))]
    sp = [pos[i] - pos[i - 1] for i in range(1, len(pos))]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=req, mode="lines", line=dict(color=C_M, width=2.2),
                             name="Espacement requis S_t(x)",
                             hovertemplate="x = %{x:.0f} cm<br>S_t requis = %{y:.1f} cm<extra></extra>"))
    fig.add_trace(go.Scatter(x=xm, y=sp, mode="lines+markers", line=dict(color=C_V, width=2, shape="hvh"),
                             marker=dict(size=7, color=C_V, line=dict(color="white", width=1.5)),
                             name="Espacement disposé",
                             hovertemplate="x = %{x:.0f} cm<br>espacement = %{y:.1f} cm<extra></extra>"))
    _layout(fig, 340)
    fig.update_xaxes(title="Position (cm)")
    fig.update_yaxes(title="Espacement (cm)", rangemode="tozero")
    fig.update_layout(hovermode="closest")
    return fig
