import pandas as pd
import numpy as np
import os
import sys
import math
from pathlib import Path

# Add scripts directory to path to import bemt
sys.path.append(str(Path(__file__).parent / "aero_models"))
from bemt import RotorConfig, Polar2D, BEMTSolver

def run_comparison(thrust_summary_file, polar_parquet, output_file):
    # Load data
    df_thrust = pd.read_parquet(thrust_summary_file)
    df_polars = pd.read_parquet(polar_parquet)
    
    # Standardize polar airfoil names to lowercase
    df_polars['airfoil'] = df_polars['airfoil'].str.lower()
    df_thrust['airfoil'] = df_thrust['airfoil'].str.lower()
    
    available_airfoils = df_polars['airfoil'].unique()
    print(f"Available airfoils in polars: {available_airfoils}")
    
    # Unique configurations based on LS_ID
    ls_ids = df_thrust['ls_id'].unique()
    
    results = []
    
    for ls_id in ls_ids:
        # Get one row to extract geometry metadata
        test_info = df_thrust[df_thrust['ls_id'] == ls_id].iloc[0]
        
        airfoil = test_info['airfoil']
        root_pitch = test_info['root_pitch']
        twist = test_info['twist_deg']
        taper = test_info['taper_ratio']
        R = test_info['R']
        B = test_info['B']
        r0 = test_info['r_root_cutout']
        c0 = test_info['c_root']
        rho = 1.204 # Standard air from bemt.py
        A = math.pi * R**2
        
        print(f"Comparing BEMT for {ls_id}: {airfoil} (Root={root_pitch}, Twist={twist}, Taper={taper})")
        
        # Filter polars for this airfoil
        df_airfoil = df_polars[df_polars['airfoil'] == airfoil].copy()
        if df_airfoil.empty:
            print(f"Warning: No polar data for airfoil {airfoil}")
            continue
        
        polar = Polar2D(df_airfoil)
        
        # Setup BEMT Solver with LS-specific geometry
        config = RotorConfig(
            twist_deg=twist,
            taper_ratio=taper,
            R=R,
            B=B,
            r_root_cutout=r0,
            c_root=c0,
            rho=rho
        )
        solver = BEMTSolver(config, polar)
        
        # Filter thrust data for this LS_ID
        test_data = df_thrust[df_thrust['ls_id'] == ls_id].copy()
        
        for _, row in test_data.iterrows():
            rpm = row['rpm']
            try:
                # Collective in BEMT is the root pitch of the printed blade
                bemt_res = solver.solve(collective_deg=root_pitch, rpm=rpm)
                
                # Calculate experimental CT, CP, and FM
                T_exp = row['Thrust_N']
                P_exp = row['power_W']
                omega = 2.0 * math.pi * rpm / 60.0
                V_tip = omega * R
                
                if T_exp > 0 and V_tip > 0:
                    CT_exp = T_exp / (rho * A * V_tip**2)
                else:
                    CT_exp = 0.0
                    
                if P_exp > 0 and V_tip > 0:
                    CP_exp = P_exp / (rho * A * V_tip**3)
                else:
                    CP_exp = 0.0
                
                if T_exp > 0 and P_exp > 0:
                    FM_exp = (T_exp**1.5) / (math.sqrt(2.0 * rho * A) * P_exp)
                else:
                    FM_exp = 0.0
                
                combined = {
                    'ls_id': ls_id,
                    'airfoil': airfoil,
                    'root_pitch': root_pitch,
                    'tip_pitch': test_info['tip_pitch'],
                    'twist_deg': twist,
                    'taper_ratio': taper,
                    'rpm': rpm,
                    'T_exp_N': T_exp,
                    'P_exp_W': P_exp,
                    'Q_exp_Nm': row['torque_Nm'],
                    'CT_exp': CT_exp,
                    'CP_exp': CP_exp,
                    'FM_exp': FM_exp,
                    'T_bemt_N': bemt_res['T_N'],
                    'P_bemt_W': bemt_res['P_W'],
                    'Q_bemt_Nm': bemt_res['Q_Nm'],
                    'CT_bemt': bemt_res['CT'],
                    'CP_bemt': bemt_res['CP'],
                    'FM_bemt': bemt_res['FM']
                }
                results.append(combined)
            except Exception as e:
                print(f"Error solving BEMT for {ls_id} at {rpm} RPM: {e}")

    if not results:
        print("No comparison results generated.")
        return

    final_df = pd.DataFrame(results)
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    final_df.to_parquet(output_file, index=False)
    final_df.to_csv(output_file.replace('.parquet', '.csv'), index=False)
    print(f"Saved comparison results to {output_file}")

if __name__ == "__main__":
    run_comparison(
        "data/processed/thrust_stand_summary.parquet",
        "data/processed/comsol_polars.parquet",
        "results/bemt_thrust_comparison.parquet"
    )
