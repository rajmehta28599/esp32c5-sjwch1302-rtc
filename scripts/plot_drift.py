#!/usr/bin/env python3
"""Drift chart from results/daily/hourly.csv (scripts/daily_summary.py).

    scripts/plot_drift.py [CSV] [OUTDIR] [--u "DD/MM/YYYY HH:MM:SS"]
                          [--name PREFIX] [--exclude "DD/MM/YYYY HH:MM" ...]
                          [--gap LABEL ...] [--no-gap-shade] [--days]
                          [--compare] [--social]

Plots RTC - PC against time since one `U` (default: the run with the most
hours), with a least-squares line and the crystal's +-20 ppm envelope.

  --name      output prefix (default "drift"): OUTDIR/PREFIX-light.svg and
              OUTDIR/PREFIX-dark.svg
  --exclude   an hourly row (its hour_ist) left out of the fit; it is still
              drawn, as a hollow marker
  --gap       label for the next shaded gap (> 1.5 h without points), in order
  --no-gap-shade  do not shade gaps (for runs logged in short clusters)
  --days      x axis in days instead of hours
  --compare   add the calculated DS1302Z+ envelopes (docs/HARDWARE.md):
              +-20 ppm with a matched 6 pF crystal, and +66..+122 ppm with
              this board's 12.5 pF crystal
  --social    also write a 1280x640 OUTDIR/social-preview.png

Requires matplotlib and numpy.
"""
import csv
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

SPEC_PPM = 20.0             # crystal tolerance at 25 C, docs/HARDWARE.md
DS_FAST_PPM = (66.0, 122.0)  # DS1302Z+ with a 12.5 pF crystal, calculated in docs/HARDWARE.md
GAP_H = 1.5

THEMES = {
    "light": dict(text="#0b0b0b", muted="#52514e", grid="#e4e3df", band="#8a8985",
                  gap="#f0efec", series="#257de0", compare="#f47230", surface="#ffffff"),
    "dark": dict(text="#f0efec", muted="#c3c2b7", grid="#383835", band="#9a9994",
                 gap="#262624", series="#338ced", compare="#e76624", surface="#0d1117"),
}

args = sys.argv[1:]


def opt(name, n=1):
    if name not in args:
        return None
    i = args.index(name)
    vals = args[i + 1:i + 1 + n] if n else []
    del args[i:i + 1 + n]
    return vals


def opt_all(name):
    out = []
    while name in args:
        out += opt(name)
    return out


social = opt("--social", 0) is not None
compare = opt("--compare", 0) is not None
days = opt("--days", 0) is not None
shade = opt("--no-gap-shade", 0) is None
u_sel = opt("--u")
prefix = (opt("--name") or ["drift"])[0]
exclude = set(opt_all("--exclude"))
gap_labels = opt_all("--gap")
csv_path = args[0] if len(args) > 0 else os.path.join("results", "daily", "hourly.csv")
outdir = args[1] if len(args) > 1 else os.path.join("docs", "images")
os.makedirs(outdir, exist_ok=True)

runs = {}
for r in csv.DictReader(open(csv_path)):
    if r["hours_since_u"]:
        runs.setdefault(r["last_u_ist"], []).append(
            (float(r["hours_since_u"]), float(r["rtc_minus_pc_ms"]) / 1000,
             r["hour_ist"] in exclude))
u = u_sel[0] if u_sel else max(runs, key=lambda k: max(p[0] for p in runs[k]))
pts = sorted(runs[u])
h = np.array([p[0] for p in pts])
y = np.array([p[1] for p in pts])
keep = np.array([not p[2] for p in pts])
slope, icept = np.polyfit(h[keep], y[keep], 1)          # s per hour, s
ppm = slope / 3600 * 1e6
res = y[keep] - (slope * h[keep] + icept)
rms_ms = np.sqrt(np.mean(res ** 2)) * 1000
gaps = [(h[i], h[i + 1]) for i in range(len(h) - 1) if h[i + 1] - h[i] > GAP_H]
print(f"U {u}: {keep.sum()} points in fit ({len(h)} drawn), {h[-1]:.2f} h, "
      f"fit {ppm:+.2f} ppm ({slope * 24:+.3f} s/day), intercept {icept * 1000:+.0f} ms, "
      f"rms {rms_ms:.0f} ms, max |res| {np.abs(res).max() * 1000:.0f} ms; "
      f"last {y[-1]:+.3f} s, {y[-1] / h[-1] / 3600 * 1e6:+.2f} ppm since U")

xs_scale = 1 / 24 if days else 1.0       # hours -> axis units
X = h * xs_scale
xmax = X[-1] * 1.04
hmax = xmax / xs_scale


def num(v, nd=2):  # signed, with a real minus sign
    return f"{v:+.{nd}f}".replace("-", "−")


def secs(ppm_, hours):
    return ppm_ * 1e-6 * 3600 * hours


def draw(ax, c, big=False):
    fs = 15 if big else 10
    xa = np.array([0, xmax])
    ha = xa / xs_scale
    spec = secs(SPEC_PPM, ha)
    ax.fill_between(xa, -spec, spec, color=c["band"], alpha=0.18, lw=0)
    ax.axhline(0, color=c["muted"], lw=0.8)
    if compare:
        ax.fill_between(xa, secs(DS_FAST_PPM[0], ha), secs(DS_FAST_PPM[1], ha),
                        color=c["compare"], alpha=0.16, lw=0)
        for p in DS_FAST_PPM:
            ax.plot(xa, secs(p, ha), color=c["compare"], lw=1.2)
    if shade:
        for i, (a, b) in enumerate(gaps):
            ax.axvspan(a * xs_scale, b * xs_scale, color=c["gap"], lw=0, zorder=0)
            if i < len(gap_labels):
                ax.text((a + b) / 2 * xs_scale, -1.2, gap_labels[i], ha="center", va="top",
                        color=c["muted"], fontsize=fs * 0.85, wrap=True)
    ax.plot(xa, slope * ha + icept, color=c["series"], lw=2, ls=(0, (4, 3)), alpha=0.7)
    ax.plot(X[keep], y[keep], "o", color=c["series"], ms=8 if big else 6.5,
            mec=c["surface"], mew=1.5, zorder=3)
    if (~keep).any():
        ax.plot(X[~keep], y[~keep], "o", mfc="none", mec=c["series"], ms=8 if big else 6.5,
                mew=1.5, zorder=3)
    unit = "days" if days else "h"
    ax.annotate(f"{num(y[-1])} s after {X[-1]:.1f} {unit}",
                (X[-1], y[-1]), xytext=(-12, -2), textcoords="offset points",
                ha="right", va="top", color=c["text"], fontsize=fs)
    who = "SJWCH1302Q-W, measured" if compare else "least-squares fit"
    ax.text(xmax * 0.015, slope * hmax * 0.55,
            f"{who}: {num(ppm, 1)} ppm\n({num(slope * 24)} s/day, fit over {keep.sum()} hourly points)",
            ha="left", va="top", color=c["text"], fontsize=fs)
    if compare:  # right end, between the +-20 band and the DS1302Z+ fast band
        ax.text(xmax * 0.985, secs(SPEC_PPM, hmax * 0.985) + secs(SPEC_PPM, hmax) * 0.08,
                f"DS1302Z+ with a matched 6 pF crystal\n(calculated) = crystal tolerance ±{SPEC_PPM:.0f} ppm",
                ha="right", va="bottom", color=c["muted"], fontsize=fs * 0.95)
    else:
        ax.text(xmax * 0.015, secs(SPEC_PPM, hmax * 0.015) + secs(SPEC_PPM, hmax) * 0.08,
                f"crystal tolerance ±{SPEC_PPM:.0f} ppm", ha="left", va="bottom",
                color=c["muted"], fontsize=fs)
    top = secs(SPEC_PPM, hmax) * 1.6 + 1
    if compare:
        mid = (DS_FAST_PPM[0] + DS_FAST_PPM[1]) / 2
        xt = xmax * 0.42
        ax.text(xt, secs(mid, xt / xs_scale) + secs(DS_FAST_PPM[1], hmax) * 0.04,
                f"DS1302Z+ with this board's 12.5 pF crystal\n(calculated): +{DS_FAST_PPM[0]:.0f} to "
                f"+{DS_FAST_PPM[1]:.0f} ppm, fast", ha="right", va="bottom", color=c["text"],
                fontsize=fs * 0.95)
        top = secs(DS_FAST_PPM[1], hmax) * 1.08
    ax.set_xlim(0, xmax)
    ax.set_ylim(min(y.min(), slope * hmax) * 1.12, top)
    ax.set_xlabel(f"{'days' if days else 'hours'} since last U (RTC set from NTP)",
                  color=c["muted"], fontsize=fs)
    ax.set_ylabel("RTC − PC clock (s)", color=c["muted"], fontsize=fs)
    ax.grid(True, color=c["grid"], lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=c["muted"], labelsize=fs * 0.9, length=0)
    for s in ax.spines.values():
        s.set_visible(False)


plt.rcParams["svg.fonttype"] = "path"
plt.rcParams["svg.hashsalt"] = "rtc"      # stable ids: no diff noise on regeneration
plt.rcParams["svg.id"] = None
for name, c in THEMES.items():
    fig, ax = plt.subplots(figsize=(9, 4.6 if compare else 4.2))
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    draw(ax, c)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, f"{prefix}-{name}.svg"), transparent=True,
                metadata={"Date": None})
    plt.close(fig)

if social:
    c = THEMES["dark"]
    fig = plt.figure(figsize=(12.8, 6.4), dpi=100, facecolor=c["surface"])
    fig.text(0.05, 0.9, "esp32c5-sjwch1302-rtc", color=c["text"], fontsize=30, weight="bold")
    fig.text(0.05, 0.83, "SJWCH1302 vs DS1302Z+ on ESP32-C5: measured drift, crystal load, bus timing",
             color=c["muted"], fontsize=16)
    ax = fig.add_axes([0.08, 0.13, 0.88, 0.62])
    ax.set_facecolor(c["surface"])
    draw(ax, c, big=True)
    fig.savefig(os.path.join(outdir, "social-preview.png"), facecolor=c["surface"],
                metadata={"Software": None})
    plt.close(fig)
