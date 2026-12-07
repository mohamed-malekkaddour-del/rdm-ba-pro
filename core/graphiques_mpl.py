"""
core/graphiques_mpl.py
======================
Versions statiques (Matplotlib) des schémas, destinées à la note de calcul PDF.
Chaque fonction renvoie une image PNG (bytes).
"""
from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

from core.graphiques import C_ACIER, C_BETON, C_BETON_BORD, C_COUR, C_CRIT, C_F, C_M, C_V  # noqa: E402

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#94a3b8",
                     "axes.grid": True, "grid.color": "#e6eaf0", "axes.spines.top": False,
                     "axes.spines.right": False})


def _png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=170, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


def png_section(res) -> bytes:
    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    if res.circle:
        ax.add_patch(Circle((res.circle / 2, res.circle / 2), res.circle / 2, fc=C_BETON, ec=C_BETON_BORD, lw=2))
        d = getattr(res, "d_int", 0)
        if d:
            ax.add_patch(Circle((res.circle / 2, res.circle / 2), d / 2, fc="white", ec=C_BETON_BORD, lw=2))
    for r in res.rects:
        ax.add_patch(Rectangle((r.z0, r.y0), r.b, r.h, fc=C_BETON, ec=C_BETON_BORD, lw=2))
    pad = 0.12 * max(res.B, res.H)
    ax.axhline(res.yG, color=C_M, ls="--", lw=1)
    ax.axvline(res.zG, color=C_V, ls="--", lw=1)
    ax.plot(res.zG, res.yG, "o", color=C_ACIER)
    ax.annotate(f"G ({res.zG:.1f} ; {res.yG:.1f})", (res.zG, res.yG), xytext=(6, 6), textcoords="offset points")
    ax.set_xlim(-pad, res.B + pad)
    ax.set_ylim(-pad, res.H + pad)
    ax.set_aspect("equal")
    ax.set_xlabel("z (cm)")
    ax.set_ylabel("y (cm)")
    return _png(fig)


def png_diagrammes(res) -> bytes:
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 7.0), sharex=True)
    for ax, y, c, t, u in zip(axs, (res.V, res.M, res.f), (C_V, C_M, C_F),
                              ("Effort tranchant V(x)", "Moment fléchissant M(x)", "Déformée f(x)"),
                              ("kN", "kN·m", "mm")):
        ax.plot(res.x, y, color=c, lw=2)
        ax.fill_between(res.x, y, color=c, alpha=0.15)
        ax.axhline(0, color="#94a3b8", lw=0.8)
        i = int(np.argmax(np.abs(y)))
        ax.plot(res.x[i], y[i], "o", color=c)
        ax.annotate(f"{y[i]:.2f} {u}", (res.x[i], y[i]), xytext=(5, 5), textcoords="offset points")
        ax.set_title(f"{t} [{u}]", loc="left", fontsize=10)
        if t != "Effort tranchant V(x)":
            ax.invert_yaxis()
    axs[-1].set_xlabel("x (m)")
    fig.tight_layout()
    return _png(fig)


def png_flambement(Ls, Pcr, L0, P0, N) -> bytes:
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    ax.plot(Ls, Pcr, color=C_V, lw=2, label="P_cr(L₀)")
    if N > 0:
        ax.axhline(N, color=C_M, ls="--", lw=1.5, label=f"N = {N:g} kN")
    ax.plot([L0], [P0], "o", color=C_ACIER, label="Poteau étudié")
    ax.set_xlabel("L₀ (m)")
    ax.set_ylabel("P_cr (kN)")
    ax.legend(frameon=False)
    return _png(fig)


def png_ferraillage(R) -> bytes:
    D = R.donnees
    L, h, c = D.L * 100, D.h, D.enrobage
    a = max(25.0, D.b)
    fig, ax = plt.subplots(figsize=(7.4, 2.6))
    ax.grid(False)
    for x0 in (-a, L):
        ax.add_patch(Rectangle((x0, -0.8 * h), a, 2.3 * h, fc="#e2e8f0", ec="#94a3b8"))
    ax.add_patch(Rectangle((0, 0), L, h, fc="#f1f5f9", ec=C_BETON_BORD, lw=1.5))
    if D.sismique and R.l_critique:
        for x0 in (0, L - R.l_critique):
            ax.add_patch(Rectangle((x0, 0), R.l_critique, h, fc=C_CRIT, alpha=0.15, ec="none"))
    for y in (c, h - c):
        ax.plot([-0.6 * a, L + 0.6 * a], [y, y], color=C_ACIER, lw=2)
    for p, z in zip(R.positions, R.zones):
        ax.plot([p, p], [0.6 * c, h - 0.6 * c], color=C_CRIT if z == "critique" else C_COUR, lw=1.2)
    ax.set_title(f"L = {L:.0f} cm — {R.n_total} cadres Ø{D.phi_t}", fontsize=10)
    ax.set_xlim(-1.1 * a, L + 1.1 * a)
    ax.set_ylim(-0.9 * h, 1.6 * h)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Position (cm) depuis le nu de l'appui gauche")
    return _png(fig)
