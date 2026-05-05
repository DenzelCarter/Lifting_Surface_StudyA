import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path

def plot_comparison(comparison_file, output_dir):
    df = pd.read_parquet(comparison_file)
    os.makedirs(output_dir, exist_ok=True)
    
    ls_ids = sorted(df['ls_id'].unique())
    
    def get_metrics(y_exp, y_bemt):
        y_exp = np.array(y_exp)
        y_bemt = np.array(y_bemt)
        mask = y_exp > 0
        if not np.any(mask): return 0, 0
        mape = np.mean(np.abs((y_exp[mask] - y_bemt[mask]) / y_exp[mask])) * 100
        ss_res = np.sum((y_exp - y_bemt)**2)
        ss_tot = np.sum((y_exp - np.mean(y_exp))**2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        return mape, r2

    def get_label(subset, mape, r2):
        row = subset.iloc[0]
        base = f"{row['ls_id']}: {row['airfoil']} R{int(row['root_pitch'])}T{int(row['tip_pitch'])}"
        return f"{base} (MAPE:{mape:.1f}%, $R^2$:{r2:.2f})"

    # 1. Thrust vs RPM
    plt.figure(figsize=(11, 7))
    for ls_id in ls_ids:
        subset = df[df['ls_id'] == ls_id].sort_values('rpm')
        mape, r2 = get_metrics(subset['T_exp_N'], subset['T_bemt_N'])
        label = get_label(subset, mape, r2)
        line, = plt.plot(subset['rpm'], subset['T_exp_N'], 'o', label=label)
        plt.plot(subset['rpm'], subset['T_bemt_N'], '--', color=line.get_color())
    
    plt.xlabel('RPM')
    plt.ylabel('Thrust (N)')
    plt.title('Thrust: Experimental vs BEMT')
    plt.legend(title="Dots: Exp, Dashed: BEMT", bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(Path(output_dir) / "thrust_comparison.pdf")
    plt.close()
    
    # 2. Power vs RPM
    plt.figure(figsize=(11, 7))
    for ls_id in ls_ids:
        subset = df[df['ls_id'] == ls_id].sort_values('rpm')
        mape, r2 = get_metrics(subset['P_exp_W'], subset['P_bemt_W'])
        label = get_label(subset, mape, r2)
        line, = plt.plot(subset['rpm'], subset['P_exp_W'], 'o', label=label)
        plt.plot(subset['rpm'], subset['P_bemt_W'], '--', color=line.get_color())
    
    plt.xlabel('RPM')
    plt.ylabel('Mechanical Power (W)')
    plt.title('Power: Experimental vs BEMT')
    plt.legend(title="Dots: Exp, Dashed: BEMT", bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(Path(output_dir) / "power_comparison.pdf")
    plt.close()

    # 3. CT vs RPM
    if 'CT_exp' in df.columns:
        plt.figure(figsize=(11, 7))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            mape, r2 = get_metrics(subset['CT_exp'], subset['CT_bemt'])
            label = get_label(subset, mape, r2)
            line, = plt.plot(subset['rpm'], subset['CT_exp'], 'o', label=label)
            plt.plot(subset['rpm'], subset['CT_bemt'], '--', color=line.get_color())
        
        plt.xlabel('RPM')
        plt.ylabel('$C_T$ (-)')
        plt.title('Thrust Coefficient: Experimental vs BEMT')
        plt.legend(title="Dots: Exp, Dashed: BEMT", bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "ct_comparison.pdf")
        plt.close()

    # 4. CP vs RPM
    if 'CP_exp' in df.columns:
        plt.figure(figsize=(11, 7))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            mape, r2 = get_metrics(subset['CP_exp'], subset['CP_bemt'])
            label = get_label(subset, mape, r2)
            line, = plt.plot(subset['rpm'], subset['CP_exp'], 'o', label=label)
            plt.plot(subset['rpm'], subset['CP_bemt'], '--', color=line.get_color())
        
        plt.xlabel('RPM')
        plt.ylabel('$C_P$ (-)')
        plt.title('Power Coefficient: Experimental vs BEMT')
        plt.legend(title="Dots: Exp, Dashed: BEMT", bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "cp_comparison.pdf")
        plt.close()

    # 5. CP vs CT
    if 'CT_exp' in df.columns and 'CP_exp' in df.columns:
        plt.figure(figsize=(11, 7))
        all_ct = []
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('CT_exp')
            mape, r2 = get_metrics(subset['CP_exp'], subset['CP_bemt'])
            label = get_label(subset, mape, r2)
            line, = plt.plot(subset['CT_exp'], subset['CP_exp'], 'o', label=label)
            plt.plot(subset['CT_bemt'], subset['CP_bemt'], '--', color=line.get_color())
            all_ct.extend(subset['CT_exp'].tolist())
        
        if all_ct:
            ct_range = np.linspace(min(all_ct)*0.9, max(all_ct)*1.1, 100)
            cp_ideal = (ct_range**1.5) / np.sqrt(2.0)
            plt.plot(ct_range, cp_ideal, 'k:', label='Ideal Hover')

        plt.xlabel('$C_T$')
        plt.ylabel('$C_P$')
        plt.title('Power Coefficient vs Thrust Coefficient')
        plt.legend(title="Dots: Exp, Dashed: BEMT", bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "cp_vs_ct.pdf")
        plt.close()

    # 6. FM vs CT
    if 'FM_exp' in df.columns and 'CT_exp' in df.columns:
        plt.figure(figsize=(11, 7))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('CT_exp')
            mape, r2 = get_metrics(subset['FM_exp'], subset['FM_bemt'])
            label = get_label(subset, mape, r2)
            line, = plt.plot(subset['CT_exp'], subset['FM_exp'], 'o', label=label)
            plt.plot(subset['CT_bemt'], subset['FM_bemt'], '--', color=line.get_color())
            
        plt.xlabel('$C_T$')
        plt.ylabel('Figure of Merit (-)')
        plt.title('Figure of Merit vs Thrust Coefficient')
        plt.legend(title="Dots: Exp, Dashed: BEMT", bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "fm_vs_ct.pdf")
        plt.close()

    # 7. FM vs RPM
    if 'FM_exp' in df.columns and 'FM_bemt' in df.columns:
        plt.figure(figsize=(11, 7))
        for ls_id in ls_ids:
            subset = df[df['ls_id'] == ls_id].sort_values('rpm')
            mape, r2 = get_metrics(subset['FM_exp'], subset['FM_bemt'])
            label = get_label(subset, mape, r2)
            line, = plt.plot(subset['rpm'], subset['FM_exp'], 'o', label=label)
            plt.plot(subset['rpm'], subset['FM_bemt'], '--', color=line.get_color())
            
        plt.xlabel('RPM')
        plt.ylabel('Figure of Merit (-)')
        plt.title('Figure of Merit: Experimental vs BEMT')
        plt.legend(title="Dots: Exp, Dashed: BEMT", bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(Path(output_dir) / "fm_comparison.pdf")
        plt.close()

if __name__ == "__main__":
    plot_comparison("results/bemt_thrust_comparison.parquet", "results/plots/rotorborne/comparison")
