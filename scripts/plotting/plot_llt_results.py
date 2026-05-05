# plot_llt_results.py
"""
Plots LLT results from results/llt_all_airfoils.csv
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

CSV_PATH = Path("results/llt_all_airfoils.csv")
SAVE_FIGS = True
OUT_DIR = Path("results/plots/wingborne")

if not CSV_PATH.exists():
    raise FileNotFoundError(f"Missing: {CSV_PATH.resolve()}")

df = pd.read_csv(CSV_PATH)
airfoils = sorted(df["airfoil"].dropna().unique().tolist())
OUT_DIR.mkdir(parents=True, exist_ok=True)

def plot_vs_alpha(ycol: str, ylabel: str, title: str, fname: str):
    plt.figure(figsize=(7, 5))
    for a in airfoils:
        d = df[df["airfoil"] == a].sort_values("alpha_deg")
        plt.plot(d["alpha_deg"], d[ycol], linewidth=2, label=a)
    plt.xlabel("AoA (deg)")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend()
    plt.tight_layout()
    if SAVE_FIGS:
        plt.savefig(OUT_DIR / fname.replace(".png", ".pdf"))
    plt.close()

plot_vs_alpha("CL", "CL", "CL vs AoA", "CL_vs_alpha.pdf")
plot_vs_alpha("CD", "CD", "CD vs AoA", "CD_vs_alpha.pdf")
plot_vs_alpha("e", "Oswald e", "Oswald efficiency vs AoA", "e_vs_alpha.pdf")
plot_vs_alpha("clamp_frac_any", "Clamp fraction", "Clamp fraction vs AoA", "clamp_vs_alpha.pdf")

# CL/CD vs alpha
plt.figure(figsize=(7, 5))
for a in airfoils:
    d = df[df["airfoil"] == a].sort_values("alpha_deg")
    ld = d["CL"] / np.maximum(d["CD"], 1e-12)
    plt.plot(d["alpha_deg"], ld, linewidth=2, label=a)
plt.xlabel("AoA (deg)")
plt.ylabel("CL/CD")
plt.title("CL/CD vs AoA")
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
if SAVE_FIGS:
    plt.savefig(OUT_DIR / "CL_over_CD_vs_alpha.pdf")
plt.close()

# CDi vs CL^2 (induced drag scaling)
plt.figure(figsize=(7, 5))
for a in airfoils:
    d = df[df["airfoil"] == a].sort_values("alpha_deg")
    plt.plot(d["CL"]**2, d["CDi"], linewidth=2, label=a)
plt.xlabel("CL^2")
plt.ylabel("CDi")
plt.title("Induced drag trend (CDi vs CL^2)")
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend()
plt.tight_layout()
if SAVE_FIGS:
    plt.savefig(OUT_DIR / "CDi_vs_CL2.pdf")
plt.close()

print(f"\n✅ Saved plots to: {OUT_DIR.resolve()}")
