import pandas as pd
import matplotlib.pyplot as plt
import os
from pathlib import Path

def plot_comparison(comparison_file, output_dir):
    df = pd.read_parquet(comparison_file)
    os.makedirs(output_dir, exist_ok=True)
    
    ls_ids = sorted(df['ls_id'].unique())
    
    # Plot Thrust vs RPM
    plt.figure(figsize=(10, 6))
    for ls_id in ls_ids:
        subset = df[df['ls_id'] == ls_id].sort_values('rpm')
        row = subset.iloc[0]
        label = f"{ls_id}: {row['airfoil']} R{int(row['root_pitch'])}T{int(row['tip_pitch'])} TA{row['taper_ratio']}"
        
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
    
    # Plot Power vs RPM
    plt.figure(figsize=(10, 6))
    for ls_id in ls_ids:
        subset = df[df['ls_id'] == ls_id].sort_values('rpm')
        row = subset.iloc[0]
        label = f"{ls_id}: {row['airfoil']} R{int(row['root_pitch'])}T{int(row['tip_pitch'])} TA{row['taper_ratio']}"
        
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

    # Plot Figure of Merit vs RPM
    if 'FM_exp' in df.columns and 'FM_bemt' in df.columns:
        plt.figure(figsize=(10, 6))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            row = subset.iloc[0]
            label = f"{ls_id}: {row['airfoil']} R{int(row['root_pitch'])}T{int(row['tip_pitch'])} TA{row['taper_ratio']}"
            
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
