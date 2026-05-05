#!/usr/bin/env python3
"""
Plots experimental rotor data: Thrust, Power, FM, CT, CP vs RPM and Collective.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path

def plot_experimental(summary_file, output_dir):
    df = pd.read_parquet(summary_file)
    os.makedirs(output_dir, exist_ok=True)
    
    ls_ids = sorted(df['ls_id'].unique())
    
    # Pre-calculate CT and CP if not present (though parse_thrust_stand.py should have them)
    # Actually, parse_thrust_stand.py doesn't compute CT, CP, FM. 
    # Let's compute them here for the pure experimental view.
    rho = 1.204
    
    def compute_metrics(row):
        R = row['R']
        A = np.pi * R**2
        rpm = row['rpm']
        omega = 2.0 * np.pi * rpm / 60.0
        V_tip = omega * R
        T = row['Thrust_N']
        P = row['power_W']
        
        if V_tip > 0:
            CT = T / (rho * A * V_tip**2)
            CP = P / (rho * A * V_tip**3)
        else:
            CT, CP = 0, 0
            
        if T > 0 and P > 0:
            FM = (T**1.5) / (np.sqrt(2.0 * rho * A) * P)
        else:
            FM = 0
        return pd.Series([CT, CP, FM])

    df[['CT', 'CP', 'FM']] = df.apply(compute_metrics, axis=1)

    def get_label(subset):
        row = subset.iloc[0]
        return f"{row['ls_id']}: {row['airfoil']} R{int(row['root_pitch'])}T{int(row['tip_pitch'])}"

    metrics = [
        ('Thrust_N', 'Thrust (N)', 'Thrust vs RPM'),
        ('power_W', 'Power (W)', 'Power vs RPM'),
        ('FM', 'Figure of Merit (-)', 'FM vs RPM'),
        ('CT', 'CT (-)', 'CT vs RPM'),
        ('CP', 'CP (-)', 'CP vs RPM')
    ]

    for col, ylabel, title in metrics:
        plt.figure(figsize=(10, 6))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            plt.plot(subset['rpm'], subset[col], '-o', label=get_label(subset), markersize=4)
        plt.xlabel('RPM')
        plt.ylabel(ylabel)
        plt.title(title)
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / f"exp_{col.lower()}_vs_rpm.pdf")
        plt.close()

    # FM vs CT
    plt.figure(figsize=(10, 6))
    for ls_id in ls_ids:
        subset = df[df['ls_id'] == ls_id].sort_values('CT')
        plt.plot(subset['CT'], subset['FM'], '-o', label=get_label(subset), markersize=4)
    plt.xlabel('CT')
    plt.ylabel('Figure of Merit (-)')
    plt.title('Experimental FM vs CT')
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(Path(output_dir) / "exp_fm_vs_ct.pdf")
    plt.close()

    print(f"Experimental plots saved to: {output_dir}")

if __name__ == "__main__":
    plot_experimental("data/processed/thrust_stand_summary.parquet", "results/plots/rotorborne/experimental")
