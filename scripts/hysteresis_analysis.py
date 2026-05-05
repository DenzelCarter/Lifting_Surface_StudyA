#!/usr/bin/env python3
"""
Hysteresis analysis for experimental rotor results.
Compares ramp-up vs ramp-down data for LS_06.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

def analyze_hysteresis(up_file, down_file, out_dir="results/hysteresis"):
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    
    # Load raw experimental data
    df_up_raw = pd.read_csv(up_file)
    df_down_raw = pd.read_csv(down_file)
    
    rho = 1.204 # Standard air density (consistent with your BEMT)
    R = 0.25
    A = np.pi * R**2
    
    processed_dfs = []
    
    for df_raw in [df_up_raw, df_down_raw]:
        # Clean column names
        df_raw.columns = [c.strip() for c in df_raw.columns]
        
        # Filter for active motor
        df_active = df_raw[df_raw['Motor Electrical Speed (RPM)'] > 100].copy()
        
        # Bin by ESC signal to get clean averages at each step
        df_binned = df_active.groupby('ESC signal (µs)').agg({
            'Motor Electrical Speed (RPM)': 'mean',
            'Torque (N·m)': 'mean',
            'Thrust (kgf)': 'mean',
            'Mechanical Power (W)': 'mean'
        }).reset_index()
        
        # Calculate derived metrics
        df_binned['rpm'] = df_binned['Motor Electrical Speed (RPM)']
        df_binned['T_N'] = df_binned['Thrust (kgf)'] * 9.80665
        df_binned['P_W'] = df_binned['Mechanical Power (W)']
        df_binned['Q_Nm'] = df_binned['Torque (N·m)']
        df_binned['omega'] = 2.0 * np.pi * df_binned['rpm'] / 60.0
        df_binned['V_tip'] = df_binned['omega'] * R
        
        # Figure of Merit
        # FM = (T^1.5) / (sqrt(2*rho*A) * P)
        df_binned['FM'] = (df_binned['T_N']**1.5) / (np.sqrt(2.0 * rho * A) * df_binned['P_W'])
        
        # CT and CP
        df_binned['CT'] = df_binned['T_N'] / (rho * A * df_binned['V_tip']**2)
        df_binned['CP'] = df_binned['P_W'] / (rho * A * df_binned['V_tip']**3)
        
        processed_dfs.append(df_binned)

    df_up = processed_dfs[0].sort_values('rpm')
    df_down = processed_dfs[1].sort_values('rpm')

    # Plot Comparison
    fig, axs = plt.subplots(2, 2, figsize=(12, 10))
    
    # 1. Thrust vs RPM
    axs[0, 0].plot(df_up['rpm'], df_up['T_N'], 'b-o', label='Ramp Up (LS_06_01)', markersize=4)
    axs[0, 0].plot(df_down['rpm'], df_down['T_N'], 'r-o', label='Ramp Down (LS_06_02)', markersize=4)
    axs[0, 0].set_xlabel('RPM')
    axs[0, 0].set_ylabel('Thrust (N)')
    axs[0, 0].set_title('Thrust Hysteresis (Binned)')
    axs[0, 0].legend()
    axs[0, 0].grid(True, alpha=0.3)
    
    # 2. Power vs RPM
    axs[0, 1].plot(df_up['rpm'], df_up['P_W'], 'b-o', label='Ramp Up', markersize=4)
    axs[0, 1].plot(df_down['rpm'], df_down['P_W'], 'r-o', label='Ramp Down', markersize=4)
    axs[0, 1].set_xlabel('RPM')
    axs[0, 1].set_ylabel('Power (W)')
    axs[0, 1].set_title('Power Hysteresis (Binned)')
    axs[0, 1].legend()
    axs[0, 1].grid(True, alpha=0.3)
    
    # 3. FM vs RPM
    axs[1, 0].plot(df_up['rpm'], df_up['FM'], 'b-o', label='Ramp Up', markersize=4)
    axs[1, 0].plot(df_down['rpm'], df_down['FM'], 'r-o', label='Ramp Down', markersize=4)
    axs[1, 0].set_xlabel('RPM')
    axs[1, 0].set_ylabel('Figure of Merit')
    axs[1, 0].set_title('FM Hysteresis (Binned)')
    axs[1, 0].legend()
    axs[1, 0].grid(True, alpha=0.3)
    
    # 4. CT vs CP
    axs[1, 1].plot(df_up['CP'], df_up['CT'], 'b-o', label='Ramp Up', markersize=4)
    axs[1, 1].plot(df_down['CP'], df_down['CT'], 'r-o', label='Ramp Down', markersize=4)
    axs[1, 1].set_xlabel('CP')
    axs[1, 1].set_ylabel('CT')
    axs[1, 1].set_title('CT vs CP (Binned)')
    axs[1, 1].legend()
    axs[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f"{out_dir}/LS_06_hysteresis_binned.pdf")
    print(f"Saved binned hysteresis plot to: {out_dir}/LS_06_hysteresis_binned.pdf")
    
    # Calculate Hysteresis Metrics
    # Interpolate both to a common RPM range for direct comparison
    min_rpm = max(df_up['rpm'].min(), df_down['rpm'].min())
    max_rpm = min(df_up['rpm'].max(), df_down['rpm'].max())
    common_rpm = np.linspace(min_rpm, max_rpm, 50)
    
    t_up_interp = np.interp(common_rpm, df_up['rpm'], df_up['T_N'])
    t_down_interp = np.interp(common_rpm, df_down['rpm'], df_down['T_N'])
    t_diff = t_down_interp - t_up_interp
    
    fm_up_interp = np.interp(common_rpm, df_up['rpm'], df_up['FM'])
    fm_down_interp = np.interp(common_rpm, df_down['rpm'], df_down['FM'])
    fm_diff = fm_down_interp - fm_up_interp
    
    metrics = {
        "max_thrust_diff_N": np.max(np.abs(t_diff)),
        "avg_thrust_diff_N": np.mean(t_diff),
        "max_fm_diff": np.max(np.abs(fm_diff)),
        "avg_fm_diff": np.mean(fm_diff),
        "thrust_loop_area": np.trapezoid(t_diff, common_rpm)
    }
    
    print("\n--- Hysteresis Metrics for LS_06 (Binned) ---")
    for k, v in metrics.items():
        if not np.isnan(v):
            print(f"{k}: {v:.6f}")
        else:
            print(f"{k}: NaN")
        
    return metrics

if __name__ == "__main__":
    analyze_hysteresis(
        "data/raw/thrust_stand/LS_06_01.csv",
        "data/raw/thrust_stand/LS_06_02_ramp_down.csv"
    )
