#!/usr/bin/env python3
"""Crystal rate vs effective load capacitance (docs/HARDWARE.md).

    scripts/plot_load.py [--ppm MEASURED] [OUTDIR]

Draws the calculated rate of the SJK-7L32768KDY2400A8 crystal against the
load capacitance the oscillator presents,

    df/f = (C1 / 2) * (1 / (C0 + CLx) - 1 / (C0 + CL))

with C1 = 3.7 fF, C0 = 1.2 pF, CL = 12.5 pF (crystal datasheet), the
crystal's +-20 ppm tolerance around it, the DS1302 design load (6 pF) and the
measured rate (default -77.37 ppm, the 41-day fit in results/RESULTS.md).
Prints the effective load the measured rate implies. Writes
OUTDIR/load-capacitance-light.svg and -dark.svg (default OUTDIR docs/images).

Requires matplotlib and numpy.
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

C1, C0, CL = 3.7e-3, 1.2, 12.5    # pF (crystal datasheet)
TOL = 20.0                         # ppm at 25 C

THEMES = {
    "light": dict(text="#0b0b0b", muted="#52514e", grid="#e4e3df", band="#8a8985",
                  series="#257de0", compare="#f47230", surface="#ffffff"),
    "dark": dict(text="#f0efec", muted="#c3c2b7", grid="#383835", band="#9a9994",
                 series="#338ced", compare="#e76624", surface="#0d1117"),
}

args = sys.argv[1:]
measured = -77.37
if "--ppm" in args:
    i = args.index("--ppm")
    measured = float(args[i + 1])
    del args[i:i + 2]
outdir = args[0] if args else os.path.join("docs", "images")
os.makedirs(outdir, exist_ok=True)


def rate(clx):
    return C1 / 2 * (1 / (C0 + clx) - 1 / (C0 + CL)) * 1e6


def load_for(ppm):  # inverse of rate()
    return 1 / (ppm * 1e-6 * 2 / C1 + 1 / (C0 + CL)) - C0


x_mid = load_for(measured)
x_lo, x_hi = sorted([load_for(measured - TOL), load_for(measured + TOL)])
print(f"measured {measured:+.2f} ppm -> effective load {x_mid:.1f} pF "
      f"({x_lo:.1f} to {x_hi:.1f} pF with the crystal's +-{TOL:.0f} ppm); "
      f"6 pF -> {rate(6):+.1f} ppm, 8 pF -> {rate(8):+.1f} ppm")


def num(v, nd=0):
    return f"{v:+.{nd}f}".replace("-", "−")


def draw(ax, c):
    fs = 10
    x = np.linspace(4, 60, 400)
    r = rate(x)
    ax.fill_between(x, r - TOL, r + TOL, color=c["band"], alpha=0.18, lw=0)
    ax.plot(x, r, color=c["text"], lw=2)
    ax.axhline(0, color=c["muted"], lw=0.8)
    ax.axhline(measured, color=c["series"], lw=2, ls=(0, (4, 3)))
    ax.axvspan(x_lo, x_hi, color=c["series"], alpha=0.10, lw=0)
    ax.plot([x_mid], [measured], "o", color=c["series"], ms=8, mec=c["surface"], mew=1.5, zorder=3)
    ax.text(5, measured - 6,
            f"SJWCH1302Q-W, measured {num(measured, 1)} ppm (dashed)\n→ effective load ≈ {x_mid:.0f} pF; "
            f"{x_lo:.0f} to {x_hi:.0f} pF (shaded)\n   allowing for the crystal's ±{TOL:.0f} ppm",
            ha="left", va="top", color=c["text"], fontsize=fs)
    for clx, label, ha, dx in [(6, "DS1302 design load 6 pF", "left", 1.2),
                               (8, "6 pF + PCB stray = 8 pF", "left", 1.2),
                               (CL, "crystal's rated CL 12.5 pF", "left", 1.2)]:
        ax.plot([clx], [rate(clx)], "o", color=c["compare"] if clx < CL else c["text"], ms=8,
                mec=c["surface"], mew=1.5, zorder=3)
        ax.annotate(f"{label}: {num(rate(clx)) if abs(rate(clx)) > 0.5 else '0'} ppm", (clx, rate(clx)), xytext=(8, 2),
                    textcoords="offset points", ha=ha, va="bottom", color=c["text"], fontsize=fs)
    ax.text(59, 165, f"grey band: crystal tolerance ±{TOL:.0f} ppm around the curve",
            ha="right", va="top", color=c["muted"], fontsize=fs)
    ax.set_xlim(4, 60)
    ax.set_ylim(-125, 175)
    ax.set_xlabel("effective load capacitance at X1/X2 (pF)", color=c["muted"], fontsize=fs)
    ax.set_ylabel("crystal rate (ppm), calculated", color=c["muted"], fontsize=fs)
    ax.grid(True, color=c["grid"], lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=c["muted"], labelsize=fs * 0.9, length=0)
    for s in ax.spines.values():
        s.set_visible(False)


plt.rcParams["svg.fonttype"] = "path"
plt.rcParams["svg.hashsalt"] = "rtc"
for name, c in THEMES.items():
    fig, ax = plt.subplots(figsize=(9, 4.4))
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    draw(ax, c)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, f"load-capacitance-{name}.svg"), transparent=True,
                metadata={"Date": None})
    plt.close(fig)
