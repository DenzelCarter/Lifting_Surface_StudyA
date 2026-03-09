import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path

def plot_comparison(comparison_file, output_dir):
    df = pd.read_parquet(comparison_file)
    os.makedirs(output_dir, exist_ok=True)
    
    ls_ids = sorted(df['ls_id'].unique())
    
    def get_label(subset):
        row = subset.iloc[0]
        return f"{row['ls_id']}: {row['airfoil']} R{int(row['root_pitch'])}T{int(row['tip_pitch'])} TA{row['taper_ratio']}"

    # 1. Thrust vs RPM
    plt.figure(figsize=(10, 6))
    for ls_id in ls_ids:
        subset = df[df['ls_id'] == ls_id].sort_values('rpm')
        label = get_label(subset)
        line, = plt.plot(subset['rpm'], subset['T_exp_N'], 'o', label=f"{label} (Exp)")
        plt.plot(subset['rpm'], subset['T_bemt_N'], '--', color=line.get_color(), label=f"{label} (BEMT)")
    plt.xlabel('RPM')
    plt.ylabel('Thrust (N)')
    plt.title('Thrust: Experimental vs BEMT')
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(Path(output_dir) / "thrust_comparison.pdf")
    plt.close()
    
    # 2. Power vs RPM
    plt.figure(figsize=(10, 6))
    for ls_id in ls_ids:
        subset = df[df['ls_id'] == ls_id].sort_values('rpm')
        label = get_label(subset)
        line, = plt.plot(subset['rpm'], subset['P_exp_W'], 'o', label=f"{label} (Exp)")
        plt.plot(subset['rpm'], subset['P_bemt_W'], '--', color=line.get_color(), label=f"{label} (BEMT)")
    plt.xlabel('RPM')
    plt.ylabel('Mechanical Power (W)')
    plt.title('Power: Experimental vs BEMT')
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(Path(output_dir) / "power_comparison.pdf")
    plt.close()

    # 3. CT vs RPM
    if 'CT_exp' in df.columns:
        plt.figure(figsize=(10, 6))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            label = get_label(subset)
            line, = plt.plot(subset['rpm'], subset['CT_exp'], 'o', label=f"{label} (Exp)")
            plt.plot(subset['rpm'], subset['CT_bemt'], '--', color=line.get_color(), label=f"{label} (BEMT)")
        plt.xlabel('RPM')
        plt.ylabel('$C_T$ (-)')
        plt.title('Thrust Coefficient: Experimental vs BEMT')
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "ct_comparison.pdf")
        plt.close()

    # 4. CP vs RPM
    if 'CP_exp' in df.columns:
        plt.figure(figsize=(10, 6))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            label = get_label(subset)
            line, = plt.plot(subset['rpm'], subset['CP_exp'], 'o', label=f"{label} (Exp)")
            plt.plot(subset['rpm'], subset['CP_bemt'], '--', color=line.get_color(), label=f"{label} (BEMT)")
        plt.xlabel('RPM')
        plt.ylabel('$C_P$ (-)')
        plt.title('Power Coefficient: Experimental vs BEMT')
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "cp_comparison.pdf")
        plt.close()

    # 5. CP vs CT (Standard Literature Plot)
    if 'CT_exp' in df.columns and 'CP_exp' in df.columns:
        plt.figure(figsize=(10, 6))
        all_ct = []
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('CT_exp')
            label = get_label(subset)
            line, = plt.plot(subset['CT_exp'], subset['CP_exp'], 'o', label=f"{label} (Exp)")
            plt.plot(subset['CT_bemt'], subset['CP_bemt'], '--', color=line.get_color(), label=f"{label} (BEMT)")
            all_ct.extend(subset['CT_exp'].tolist())
            all_ct.extend(subset['CT_bemt'].tolist())
        
        # Plot Ideal Hover Line: CP = CT^1.5 / sqrt(2)
        if all_ct:
            ct_range = np.linspace(min(all_ct)*0.9, max(all_ct)*1.1, 100)
            cp_ideal = (ct_range**1.5) / np.sqrt(2.0)
            plt.plot(ct_range, cp_ideal, 'k:', label='Ideal Hover (Momentum Theory)')

        plt.xlabel('$C_T$')
        plt.ylabel('$C_P$')
        plt.title('Power Coefficient vs Thrust Coefficient')
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "cp_vs_ct.pdf")
        plt.close()

    # 6. FM vs CT (Standard Literature Plot)
    if 'FM_exp' in df.columns and 'CT_exp' in df.columns:
        plt.figure(figsize=(10, 6))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('CT_exp')
            label = get_label(subset)
            line, = plt.plot(subset['CT_exp'], subset['FM_exp'], 'o', label=f"{label} (Exp)")
            plt.plot(subset['CT_bemt'], subset['FM_bemt'], '--', color=line.get_color(), label=f"{label} (BEMT)")
            
        plt.xlabel('$C_T$')
        plt.ylabel('Figure of Merit (-)')
        plt.title('Figure of Merit vs Thrust Coefficient')
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "fm_vs_ct.pdf")
        plt.close()

    # 7. FM vs RPM (Existing)
    if 'FM_exp' in df.columns and 'FM_bemt' in df.columns:
        plt.figure(figsize=(10, 6))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            label = get_label(subset)
            line, = plt.plot(subset['rpm'], subset['FM_exp'], 'o', label=f"{label} (Exp)")
            plt.plot(subset['rpm'], subset['FM_bemt'], '--', color=line.get_color(), label=f"{label} (BEMT)")
            
        plt.xlabel('RPM')
        plt.ylabel('Figure of Merit (-)')
        plt.title('Figure of Merit: Experimental vs BEMT')
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "fm_comparison.pdf")
        plt.close()

if __name__ == "__main__":
    plot_comparison("results/bemt_thrust_comparison.parquet", "results/plots/bemt")
