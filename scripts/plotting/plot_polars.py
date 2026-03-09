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

def make_plot(ycol, ylabel, filename):
    plt.figure(figsize=(7, 5))
    for a in airfoils:
        dfa = df[df["airfoil"] == a]
        dfi = interp_to_Re(dfa, Re_target)
        plt.plot(dfi["aoa_deg"], dfi[ycol], linewidth=2, label=a)
    plt.xlabel("Angle of Attack (deg)")
    plt.ylabel(ylabel)
    plt.title(f"{ylabel} vs AoA @ Re={int(Re_target):,}")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    if SAVE_FIGS: plt.savefig(OUT_DIR / filename.replace(".png", ".pdf"))
    plt.close()

make_plot("cl", "Cl", "cl_vs_aoa.pdf")
make_plot("cd", "Cd", "cd_vs_aoa.pdf")
make_plot("cm", "Cm", "cm_vs_aoa.pdf")

plt.figure(figsize=(7, 5))
for a in airfoils:
    dfa = df[df["airfoil"] == a]
    dfi = interp_to_Re(dfa, Re_target)
    clcd = dfi["cl"] / dfi["cd"]
    plt.plot(dfi["aoa_deg"], clcd, linewidth=2, label=a)
plt.xlabel("Angle of Attack (deg)")
plt.ylabel("Cl/Cd")
plt.title(f"Cl/Cd vs AoA @ Re={int(Re_target):,}")
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
plt.tight_layout()
if SAVE_FIGS: plt.savefig(OUT_DIR / "clcd_vs_aoa.pdf")
plt.close()

print(f"\n✅ Plots saved to {OUT_DIR.resolve()}")
