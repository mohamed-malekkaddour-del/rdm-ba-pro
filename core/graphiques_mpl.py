"""
core/graphiques_mpl.py
======================
Figures Matplotlib haute résolution destinées à la note de calcul PDF.

Charte « impression » : fond blanc pur, axes noirs, grille grise fine
(millimétrée), courbes sombres et saturées (bleu foncé, rouge brique,
vert foncé), hachures noires pour le béton. Aucune couleur pastel.
Chaque fonction renvoie une image PNG (bytes).
"""
from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402
from matplotlib.ticker import AutoMinorLocator  # noqa: E402

# Couleurs propres au PDF (sombres et saturées, lisibles à l'impression),
# volontairement indépendantes des couleurs de l'interface écran.
C_V = "#0B3C8C"             # effort tranchant : bleu foncé
C_M = "#A93226"             # moment fléchissant : rouge brique
C_F = "#1D6B3A"             # déformée : vert foncé
C_ACIER = "#111827"
C_CADRE = "#0B3C8C"
C_CRITIQUE = "#C0571A"

DPI = 220
NOIR = "#000000"
ORANGE_FONCE = "#B9520F"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": NOIR,
    "axes.facecolor": "white", "figure.facecolor": "white", "savefig.facecolor": "white",
    "axes.edgecolor": NOIR, "axes.linewidth": 0.9, "axes.labelcolor": NOIR, "axes.titlecolor": NOIR,
    "xtick.color": NOIR, "ytick.color": NOIR, "axes.titleweight": "bold",
    "hatch.color": "#1F2937", "hatch.linewidth": 0.6,
})


def _millimetre(ax):
    """Grille principale + secondaire grises fines."""
    ax.xaxis.set_minor_locator(AutoMinorLocator(5))
    ax.yaxis.set_minor_locator(AutoMinorLocator(5))
    ax.grid(True, which="major", color="#8C96A3", linewidth=0.55)
    ax.grid(True, which="minor", color="#C8CED6", linewidth=0.3)
    ax.set_axisbelow(True)


def _png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


# =============================================================================
def png_section(res) -> bytes:
    fig, ax = plt.subplots(figsize=(4.4, 4.4))
    _millimetre(ax)
    if res.circle:
        ax.add_patch(Circle((res.circle / 2, res.circle / 2), res.circle / 2, fc="white", ec=NOIR, lw=1.6,
                            hatch="////"))
        d = getattr(res, "d_int", 0)
        if d:
            ax.add_patch(Circle((res.circle / 2, res.circle / 2), d / 2, fc="white", ec=NOIR, lw=1.6))
    for r in res.rects:
        ax.add_patch(Rectangle((r.z0, r.y0), r.b, r.h, fc="white", ec=NOIR, lw=1.6, hatch="////"))
    pad = 0.12 * max(res.B, res.H)
    ax.axhline(res.yG, color=C_M, ls="-.", lw=1.1, label="Axe x (G)")
    ax.axvline(res.zG, color=C_V, ls="-.", lw=1.1, label="Axe y (G)")
    ax.plot(res.zG, res.yG, "o", color=ORANGE_FONCE, ms=7, mec=NOIR, zorder=5)
    ax.annotate(f"G ({res.zG:.2f} ; {res.yG:.2f}) cm", (res.zG, res.yG), xytext=(6, 6),
                textcoords="offset points", fontweight="bold",
                bbox=dict(fc="white", ec=NOIR, lw=0.6, pad=2))
    ax.set_xlim(-pad, res.B + pad)
    ax.set_ylim(-pad, res.H + pad)
    ax.set_aspect("equal")
    ax.set_xlabel("z (cm)")
    ax.set_ylabel("y (cm)")
    ax.legend(loc="upper right", fontsize=7.5, framealpha=1, edgecolor=NOIR)
    return _png(fig)


def png_schema_poutre(appuis, L, ponctuelles, reparties) -> bytes:
    from core.poutres import APPUI_SIMPLE, ENCASTREMENT
    fig, ax = plt.subplots(figsize=(7.2, 1.9))
    ax.axis("off")
    ax.add_patch(Rectangle((0, -0.05), L, 0.1, fc="#1B365D", ec=NOIR))
    s = 0.03 * L
    for ap in appuis:
        xa = ap.x
        if ap.type == ENCASTREMENT:
            if xa <= 1e-9 or xa >= L - 1e-9:
                x0 = -0.03 * L if xa <= 1e-9 else L
                ax.add_patch(Rectangle((x0, -0.6), 0.03 * L, 1.2, fc="white", ec=NOIR, hatch="////"))
            else:
                ax.add_patch(Rectangle((xa - 0.6 * s, -0.55), 1.2 * s, 0.5, fc="white", ec=NOIR, hatch="////"))
            ax.text(xa, -0.82, ap.nom, ha="center", fontweight="bold")
            continue
        ax.fill([xa, xa - s, xa + s], [-0.05, -0.33, -0.33], fc="white", ec=NOIR, lw=1.2)
        if ap.type == APPUI_SIMPLE:
            ax.plot([xa - 0.55 * s, xa + 0.55 * s], [-0.385, -0.385], "o", ms=4.5, mfc="white", mec=NOIR, mew=1)
            ax.plot([xa - 1.4 * s, xa + 1.4 * s], [-0.45, -0.45], color=NOIR, lw=1)
        else:
            ax.add_patch(Rectangle((xa - 1.4 * s, -0.45), 2.8 * s, 0.12, fc="white", ec=NOIR, lw=0.8, hatch="////"))
        ax.text(xa, -0.68, ap.nom, ha="center", fontweight="bold")
    qmax = max([abs(c.q) for c in reparties] + [1e-9])
    for c in reparties:
        hq = 0.25 + 0.35 * abs(c.q) / qmax
        ax.add_patch(Rectangle((c.x1, 0.08), c.x2 - c.x1, hq, fc="none", ec=C_V, lw=1))
        for xx in np.linspace(c.x1, c.x2, max(3, int(8 * (c.x2 - c.x1) / L) + 2)):
            ax.annotate("", (xx, 0.08), (xx, 0.08 + hq), arrowprops=dict(arrowstyle="->", color=C_V, lw=1))
        ax.text((c.x1 + c.x2) / 2, 0.14 + hq, f"q = {c.q:g} kN/m", ha="center", color=NOIR)
    for c in ponctuelles:
        ax.annotate("", (c.a, 0.08), (c.a, 1.0), arrowprops=dict(arrowstyle="-|>", color=ORANGE_FONCE, lw=2))
        ax.text(c.a, 1.07, f"P = {c.P:g} kN", ha="center", color=NOIR)
    ax.set_xlim(-0.08 * L, 1.08 * L)
    ax.set_ylim(-0.95, 1.3)
    return _png(fig)


def png_diagrammes(res) -> bytes:
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 7.4), sharex=True)
    for k, (ax, y, c, t, u) in enumerate(zip(axs, (res.V, res.M, res.f), (C_V, C_M, C_F),
                                             ("Effort tranchant V(x)", "Moment fléchissant M(x)",
                                              "Déformée f(x)"), ("kN", "kN·m", "mm"))):
        _millimetre(ax)
        ax.plot(res.x, y, color=c, lw=1.8)
        # hachures foncées (pas d'aplat pastel) pour une lecture nette à l'impression
        ax.fill_between(res.x, y, facecolor="none", edgecolor=c, hatch="////", lw=0)
        ax.axhline(0, color=NOIR, lw=0.9)
        i = int(np.argmax(np.abs(y)))
        ax.plot(res.x[i], y[i], "o", color=ORANGE_FONCE, mec=NOIR, ms=6, zorder=5)
        ax.annotate(f"{y[i]:.2f} {u}  (x = {res.x[i]:.2f} m)", (res.x[i], y[i]), xytext=(8, 6),
                    textcoords="offset points", fontweight="bold",
                    bbox=dict(fc="white", ec=NOIR, lw=0.6, pad=2))
        ax.set_title(f"{t} [{u}]", loc="left", fontsize=10)
        ax.set_ylabel(u)
        lo, hi = float(min(y.min(), 0)), float(max(y.max(), 0))
        pad = 0.2 * max(hi - lo, 1e-9)
        ax.set_ylim(lo - pad, hi + pad)
        if k > 0:
            ax.invert_yaxis()
    axs[-1].set_xlabel("x (m)")
    fig.tight_layout()
    return _png(fig)


def png_flambement(Ls, Pcr, L0, P0, N) -> bytes:
    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    _millimetre(ax)
    ax.plot(Ls, Pcr, color=C_V, lw=2, label="P_cr(L₀)")
    if N > 0:
        ax.axhline(N, color=ORANGE_FONCE, ls="--", lw=1.6, label=f"N = {N:g} kN")
    ax.plot([L0], [P0], "o", color=C_M, mec=NOIR, ms=8, label=f"Poteau étudié : P_cr = {P0:,.1f} kN"
            .replace(",", " "))
    ax.set_ylim(0, 1.12 * max(max(Pcr), N))
    ax.set_xlabel("Longueur libre L₀ (m)")
    ax.set_ylabel("P_cr (kN)")
    ax.legend(framealpha=1, edgecolor=NOIR)
    return _png(fig)


def png_ferraillage(R) -> bytes:
    D = R.donnees
    L, h, c = D.L * 100, D.h, D.enrobage
    a = max(25.0, D.b)
    fig, ax = plt.subplots(figsize=(7.6, 2.8))
    for x0 in (-a, L):
        ax.add_patch(Rectangle((x0, -0.8 * h), a, 2.3 * h, fc="white", ec=NOIR, lw=1, hatch="\\\\\\\\"))
    ax.add_patch(Rectangle((0, 0), L, h, fc="white", ec=NOIR, lw=1.4))
    if D.sismique and R.l_critique:
        for x0 in (0, L - R.l_critique):
            ax.add_patch(Rectangle((x0, 0), R.l_critique, h, fc="none", ec=ORANGE_FONCE, lw=1.2, ls="--"))
            ax.text(x0 + R.l_critique / 2, -0.22 * h, f"Zone critique {R.l_critique:.0f} cm", ha="center",
                    va="top", color=ORANGE_FONCE, fontweight="bold", fontsize=8)
    for y in (c, h - c):
        ax.plot([-0.6 * a, L + 0.6 * a], [y, y], color=C_ACIER, lw=2.2)
    for p, z in zip(R.positions, R.zones):
        ax.plot([p, p], [0.6 * c, h - 0.6 * c], color=C_CRITIQUE if z == "critique" else C_CADRE, lw=1.3)
    ax.annotate("", (0, 1.12 * h), (L, 1.12 * h), arrowprops=dict(arrowstyle="<->", color=NOIR, lw=0.8))
    ax.text(L / 2, 1.18 * h, f"L = {L:.0f} cm — {R.n_total} cadres Ø{D.phi_t}", ha="center", fontweight="bold")
    ax.set_xlim(-1.1 * a, L + 1.1 * a)
    ax.set_ylim(-0.9 * h, 1.6 * h)
    ax.set_yticks([])
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.set_xlabel("Position (cm) depuis le nu de l'appui gauche")
    return _png(fig)


def png_coupe(R) -> bytes:
    D = R.donnees
    b, h, c = D.b, D.h, D.enrobage
    phi = D.phi_t / 10
    fig, ax = plt.subplots(figsize=(2.8, 3.6))
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), b, h, fc="white", ec=NOIR, lw=1.6, hatch="..."))
    x0, x1, y0, y1 = c + phi / 2, b - c - phi / 2, c + phi / 2, h - c - phi / 2
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="white", ec=C_CADRE, lw=2.4))
    if D.n_brins == 3:
        ax.plot([b / 2, b / 2], [y0, y1], color=C_CRITIQUE, lw=2.4)
    elif D.n_brins == 4:
        w = (x1 - x0) / 3
        ax.add_patch(Rectangle((b / 2 - w / 2, y0), w, y1 - y0, fc="none", ec=C_CRITIQUE, lw=2.4))
    r = D.phi_l / 20
    for y in (y0 + phi / 2 + r, y1 - phi / 2 - r):
        for x in np.linspace(x0 + phi / 2 + r, x1 - phi / 2 - r, 3 if b >= 25 else 2):
            ax.add_patch(Circle((x, y), r, fc=C_ACIER, ec=C_ACIER))
    ax.text(b / 2, -0.07 * h, f"b = {b:g} cm", ha="center", va="top")
    ax.text(b * 1.06, h / 2, f"h = {h:g} cm", rotation=90, va="center")
    ax.set_xlim(-0.1 * b, 1.25 * b)
    ax.set_ylim(-0.15 * h, 1.05 * h)
    ax.set_aspect("equal")
    return _png(fig)


def png_espacements(R, espacement_requis) -> bytes:
    D = R.donnees
    L = D.L * 100
    xs = np.linspace(0, L, 300)
    req = [espacement_requis(R, x) for x in xs]
    pos = R.positions
    xm = [(pos[i] + pos[i - 1]) / 2 for i in range(1, len(pos))]
    sp = [pos[i] - pos[i - 1] for i in range(1, len(pos))]
    fig, ax = plt.subplots(figsize=(7.0, 2.8))
    _millimetre(ax)
    ax.plot(xs, req, color=C_M, lw=1.8, label="Espacement requis S_t(x)")
    ax.step(xm, sp, where="mid", color=C_V, lw=1.6, label="Espacement disposé")
    ax.plot(xm, sp, "o", color=C_V, ms=3.5)
    ax.set_ylim(0, max(max(req), max(sp) if sp else 1) * 1.15)
    ax.set_xlabel("Position (cm)")
    ax.set_ylabel("Espacement (cm)")
    ax.legend(framealpha=1, edgecolor=NOIR, fontsize=8)
    return _png(fig)


def png_mode_flambement(condition: str) -> bytes:
    from core.graphiques import MODES
    y = np.linspace(0, 1, 200)
    w = MODES[condition](y)
    w = 0.25 * w / np.max(np.abs(w))
    fig, ax = plt.subplots(figsize=(1.8, 3.2))
    ax.axis("off")
    ax.plot(np.zeros_like(y), y, color="#4B5563", ls=":", lw=1)
    ax.plot(w, y, color=C_V, lw=2.4)
    ax.annotate("N", (0, 1.0), (0, 1.17), ha="center", color=ORANGE_FONCE, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=ORANGE_FONCE, lw=1.8))
    ax.set_xlim(-0.4, 0.4)
    ax.set_ylim(-0.05, 1.22)
    ax.set_aspect("equal")
    return _png(fig)
