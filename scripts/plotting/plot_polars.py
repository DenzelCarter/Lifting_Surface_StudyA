#!/usr/bin/env python3

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PARQUET_PATH = Path("data/processed/comsol_polars.parquet")
Re_target = 300000
SAVE_FIGS = True
OUT_DIR = Path("results/plots/polars")

df = pd.read_parquet(PARQUET_PATH)
if "aoa_deg" not in df.columns:
    for cand in ["aoa (deg)", "aoa"]:
        if cand in df.columns: df = df.rename(columns={cand: "aoa_deg"})

airfoils = sorted(df["airfoil"].unique())
OUT_DIR.mkdir(parents=True, exist_ok=True)

def interp_to_Re(df_airfoil, Re_target):
    Re_levels = np.sort(df_airfoil["Re"].unique())
    Re_target = np.clip(Re_target, Re_levels.min(), Re_levels.max())
    if Re_target <= Re_levels[0]: return df_airfoil[df_airfoil["Re"] == Re_levels[0]].copy()
    if Re_target >= Re_levels[-1]: return df_airfoil[df_airfoil["Re"] == Re_levels[-1]].copy()
    j = np.searchsorted(Re_levels, Re_target) - 1
    Re0, Re1 = Re_levels[j], Re_levels[j + 1]
    df0, df1 = df_airfoil[df_airfoil["Re"] == Re0].sort_values("aoa_deg"), df_airfoil[df_airfoil["Re"] == Re1].sort_values("aoa_deg")
    aoa = df0["aoa_deg"].values
    t = (Re_target - Re0) / (Re1 - Re0)
    cl1_interp = np.interp(aoa, df1["aoa_deg"], df1["cl"])
    cd1_interp = np.interp(aoa, df1["aoa_deg"], df1["cd"])
    cm1_interp = np.interp(aoa, df1["aoa_deg"], df1["cm"])
    cl = df0["cl"].values + t * (cl1_interp - df0["cl"].values)
    cd = df0["cd"].values + t * (cd1_interp - df0["cd"].values)
    cm = df0["cm"].values + t * (cm1_interp - df0["cm"].values)
    return pd.DataFrame({"aoa_deg": aoa, "cl": cl, "cd": cd, "cm": cm})

def plot_suite(subset_airfoils, output_dir, title_suffix=""):
    output_dir.mkdir(parents=True, exist_ok=True)
    
    def make_plot(ycol, ylabel, filename):
        plt.figure(figsize=(9, 6))
        colors = plt.cm.tab20(np.linspace(0, 1, len(subset_airfoils)))
        linestyles = ['-', '--', '-.', ':']
        
        for i, a in enumerate(subset_airfoils):
            dfa = df[df["airfoil"] == a]
            dfi = interp_to_Re(dfa, Re_target)
            ls = linestyles[i % len(linestyles)]
            plt.plot(dfi["aoa_deg"], dfi[ycol], linewidth=2, label=a, 
                     color=colors[i], linestyle=ls)
        
        plt.xlabel("Angle of Attack (deg)")
        plt.ylabel(ylabel)
        plt.title(f"{ylabel} vs AoA @ Re={int(Re_target):,}{title_suffix}")
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small', ncol=1)
        plt.tight_layout()
        if SAVE_FIGS: plt.savefig(output_dir / filename.replace(".png", ".pdf"))
        plt.close()

    make_plot("cl", "Cl", "cl_vs_aoa.pdf")
    make_plot("cd", "Cd", "cd_vs_aoa.pdf")
    make_plot("cm", "Cm", "cm_vs_aoa.pdf")

    # Cl/Cd Plot
    plt.figure(figsize=(9, 6))
    colors = plt.cm.tab20(np.linspace(0, 1, len(subset_airfoils)))
    linestyles = ['-', '--', '-.', ':']

    for i, a in enumerate(subset_airfoils):
        dfa = df[df["airfoil"] == a]
        dfi = interp_to_Re(dfa, Re_target)
        clcd = dfi["cl"] / dfi["cd"]
        ls = linestyles[i % len(linestyles)]
        plt.plot(dfi["aoa_deg"], clcd, linewidth=2, label=a,
                 color=colors[i], linestyle=ls)

    plt.xlabel("Angle of Attack (deg)")
    plt.ylabel("Cl/Cd")
    plt.title(f"Cl/Cd vs AoA @ Re={int(Re_target):,}{title_suffix}")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small', ncol=1)
    plt.tight_layout()
    if SAVE_FIGS: plt.savefig(output_dir / "clcd_vs_aoa.pdf")
    plt.close()

# 1. Plot all airfoils
print(f"Generating overall plots for {len(airfoils)} airfoils...")
plot_suite(airfoils, OUT_DIR)

# 2. Plot specific thicknesses
THICKNESSES = [12, 14, 18]
for t in THICKNESSES:
    t_str = str(t)
    # Filter airfoils that have the thickness in their name (e.g., "12" in "elli0012")
    # Using regex or simple check. Most follow '...XXYY' where YY is thickness.
    subset = [a for a in airfoils if t_str in a]
    if not subset:
        print(f"No airfoils found for thickness {t}%")
        continue
    
    print(f"Generating plots for thickness {t}% ({len(subset)} airfoils)...")
    t_dir = OUT_DIR / f"thickness_{t}"
    plot_suite(subset, t_dir, title_suffix=f" ({t}% Thickness)")

print(f"\n✅ All plots saved to {OUT_DIR.resolve()}")
