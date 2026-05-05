#!/usr/bin/env python3
"""
Runs a single BEMT simulation and plots the spanwise distribution of 
aerodynamic parameters (Cl, Cd, Alpha, Lift, Drag, etc.).
"""

import sys
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Add aero_models to path
sys.path.append(str(Path(__file__).parent.parent / "aero_models"))
from bemt import RotorConfig, Polar2D, BEMTSolver

def plot_spanwise_bemt(airfoil_name="naca0018", collective_deg=10, rpm=5000):
    # Load polars
    polar_path = Path("data/processed/comsol_polars.parquet")
    if not polar_path.exists():
        print(f"Error: Polar file {polar_path} not found.")
        return

    df_polars = pd.read_parquet(polar_path)
    df_airfoil = df_polars[df_polars['airfoil'].str.lower() == airfoil_name.lower()].copy()
    
    if df_airfoil.empty:
        print(f"Error: No polar data for airfoil '{airfoil_name}'")
        print(f"Available airfoils: {df_polars['airfoil'].unique()}")
        return

    # Solver setup
    polar = Polar2D(df_airfoil)
    config = RotorConfig() # Use defaults or customize as needed
    solver = BEMTSolver(config, polar)
    
    # Solve with detailed output
    summary, df_span = solver.solve(collective_deg=collective_deg, rpm=rpm, return_detailed=True)
    
    print(f"--- BEMT Result: {airfoil_name} @ {rpm} RPM, {collective_deg} deg Collective ---")
    print(f"Thrust: {summary['T_N']:.3f} N")
    print(f"Power:  {summary['P_W']:.3f} W")
    print(f"FM:     {summary['FM']:.3f}")
    
    # Plotting
    fig, axs = plt.subplots(2, 2, figsize=(12, 10), sharex=True)
    
    # 1. Cl and Cd
    ax1 = axs[0, 0]
    ax1.plot(df_span["r_R"], df_span["cl"], 'b-', label="Cl")
    ax1.set_ylabel("Lift Coefficient (Cl)", color='b')
    ax1.tick_params(axis='y', labelcolor='b')
    ax1.grid(True, linestyle='--', alpha=0.6)
    
    ax1b = ax1.twinx()
    ax1b.plot(df_span["r_R"], df_span["cd"], 'r-', label="Cd")
    ax1b.set_ylabel("Drag Coefficient (Cd)", color='r')
    ax1b.tick_params(axis='y', labelcolor='r')
    ax1.set_title("Spanwise Cl and Cd")
    
    # 2. Alpha and Theta
    ax2 = axs[0, 1]
    ax2.plot(df_span["r_R"], df_span["theta_deg"], 'k--', label="Twist (Theta)")
    ax2.plot(df_span["r_R"], df_span["alpha_deg"], 'g-', label="AoA (Alpha)")
    ax2.set_ylabel("Angle (deg)")
    ax2.set_title("Twist and Angle of Attack")
    ax2.legend()
    ax2.grid(True, linestyle='--', alpha=0.6)
    
    # 3. dT/dr and dQ/dr (scaled)
    ax3 = axs[1, 0]
    ax3.plot(df_span["r_R"], df_span["dT_dr"], 'b-', label="dT/dr (N/m)")
    ax3.set_ylabel("Thrust Load (N/m)")
    ax3.set_title("Spanwise Thrust Distribution")
    ax3.grid(True, linestyle='--', alpha=0.6)
    
    # 4. Induced Velocity
    ax4 = axs[1, 1]
    ax4.plot(df_span["r_R"], df_span["vi"], 'm-')
    ax4.set_ylabel("Induced Velocity (m/s)")
    ax4.set_title("Induced Velocity (vi)")
    ax4.grid(True, linestyle='--', alpha=0.6)
    
    for ax in axs[1, :]:
        ax.set_xlabel("r/R")
        
    plt.suptitle(f"BEMT Spanwise Profile: {airfoil_name}\nCollective={collective_deg}°, RPM={rpm}", fontsize=14)
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    
    out_dir = Path("results/plots/rotorborne/bemt")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"spanwise_{airfoil_name}_c{collective_deg}_r{rpm}.pdf"
    plt.savefig(out_path)
    print(f"Saved spanwise plot to: {out_path}")
    plt.close()

if __name__ == "__main__":
    # Default run
    plot_spanwise_bemt(airfoil_name="naca0018", collective_deg=12, rpm=6000)
    # High RPM run
    plot_spanwise_bemt(airfoil_name="naca0018", collective_deg=12, rpm=8000)
