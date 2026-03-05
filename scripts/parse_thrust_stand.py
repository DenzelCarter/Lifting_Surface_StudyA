import pandas as pd
import numpy as np
import os
import re
from pathlib import Path

def parse_ls_filename(filename):
    # Pattern: LS_XX_YY.csv
    match = re.match(r"(LS_\d+)_(\d+)\.csv", filename)
    if match:
        ls_id = match.group(1)
        test_num = int(match.group(2))
        return ls_id, test_num
    return None

def process_thrust_stand_data(input_dir, log_file, output_file):
    input_path = Path(input_dir)
    log_df = pd.read_csv(log_file)
    log_df['ls_id'] = log_df['ls_id'].str.strip()
    
    all_data = []

    for file in input_path.glob("LS_*.csv"):
        metadata = parse_ls_filename(file.name)
        if not metadata:
            continue
        
        ls_id, test_num = metadata
        
        # Get geometry from log
        rotor_info = log_df[log_df['ls_id'] == ls_id]
        if rotor_info.empty:
            print(f"Warning: No entry for {ls_id} in {log_file}")
            continue
            
        rotor_info = rotor_info.iloc[0]
        print(f"Processing {file.name}: ID={ls_id}, Airfoil={rotor_info['airfoil']}, Taper={rotor_info['taper_ratio']}")

        df = pd.read_csv(file)
        df.columns = [c.strip() for c in df.columns]
        
        if 'ESC signal (µs)' not in df.columns:
            continue
            
        df = df[df['Motor Electrical Speed (RPM)'] > 100].copy()
        
        summary = df.groupby('ESC signal (µs)').agg({
            'Motor Electrical Speed (RPM)': 'mean',
            'Torque (N·m)': 'mean',
            'Thrust (kgf)': 'mean',
            'Mechanical Power (W)': 'mean'
        }).reset_index()
        
        summary['Thrust_N'] = summary['Thrust (kgf)'] * 9.80665
        summary['ls_id'] = ls_id
        summary['test_num'] = test_num
        
        # Attach all rotor metadata
        for col in log_df.columns:
            if col != 'ls_id':
                summary[col] = rotor_info[col]
        
        # Compute twist for convenience
        summary['twist_deg'] = rotor_info['tip_pitch'] - rotor_info['root_pitch']
        
        all_data.append(summary)

    if not all_data:
        print("No data processed.")
        return

    final_df = pd.concat(all_data, ignore_index=True)
    final_df = final_df.rename(columns={
        'Motor Electrical Speed (RPM)': 'rpm',
        'Torque (N·m)': 'torque_Nm',
        'Mechanical Power (W)': 'power_W',
        'ESC signal (µs)': 'esc_signal'
    })
    
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    final_df.to_parquet(output_file, index=False)
    final_df.to_csv(output_file.replace('.parquet', '.csv'), index=False)
    print(f"Saved processed data to {output_file}")

if __name__ == "__main__":
    process_thrust_stand_data(
        "data/raw/thrust_stand", 
        "data/raw/thrust_stand/rotor_log.csv", 
        "data/processed/thrust_stand_summary.parquet"
    )
