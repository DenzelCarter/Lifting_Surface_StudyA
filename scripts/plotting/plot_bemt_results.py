#!/usr/bin/env python3
"""
Plot results from bemt_all_airfoils.csv
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

CSV_PATH = Path("results/bemt_all_airfoils.csv")
SAVE_FIGS = True
OUT_DIR = Path("results/plots/rotorborne/bemt")

if not CSV_PATH.exists():
    raise FileNotFoundError(f"CSV not found: {CSV_PATH.resolve()}")

df = pd.read_csv(CSV_PATH)
airfoils = sorted(df["airfoil"].unique())
rpms = sorted(df["rpm"].unique())
OUT_DIR.mkdir(parents=True, exist_ok=True)

def make_plot(ycol, ylabel, title, filename):
    plt.figure(figsize=(9, 6))
    for a in airfoils:
        for r in rpms:
            df_sub = df[(df["airfoil"] == a) & (df["rpm"] == r)].sort_values("collective_deg")
            if df_sub.empty: continue
            label = f"{a}"
            if len(rpms) > 1: label += f" @ {int(r)} RPM"
            plt.plot(df_sub["collective_deg"], df_sub[ycol], marker="o", markersize=4, linewidth=1.5, label=label)

    plt.xlabel("Collective Pitch (deg)")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    plt.tight_layout()
    if SAVE_FIGS:
        plt.savefig(OUT_DIR / filename.replace(".png", ".pdf"))
    plt.close()

make_plot("T_N", "Thrust (N)", "Thrust vs Collective", "thrust_vs_collective.pdf")
make_plot("P_W", "Power (W)", "Power vs Collective", "power_vs_collective.pdf")
make_plot("FM", "Figure of Merit (-)", "Figure of Merit vs Collective", "fm_vs_collective.pdf")
make_plot("clamp_frac_any", "Clamp Fraction (-)", "Clamp Fraction vs Collective", "clamp_vs_collective.pdf")

if {"CT", "CP"}.issubset(df.columns):
    make_plot("CT", "CT (-)", "CT vs Collective", "CT_vs_collective.pdf")
    make_plot("CP", "CP (-)", "CP vs Collective", "CP_vs_collective.pdf")

print(f"\n✅ Plots saved to: {OUT_DIR.resolve()}")
