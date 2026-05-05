#!/usr/bin/env python3
"""
Parses OpenFOAM forceCoeffs results from a sweep and summarizes them into a CSV.
"""

import os
import pandas as pd
from pathlib import Path

def extract_polars():
    base_dir = Path("openfoam/polar_runs")
    results = []
    
    if not base_dir.exists():
        print(f"Directory {base_dir} not found.")
        return

    for case_dir in base_dir.iterdir():
        if not case_dir.is_dir(): continue
        
        # Parse parameters from folder name
        # Format: {airfoil}_Re{re}_AoA{aoa}
        parts = case_dir.name.split('_')
        if len(parts) < 3: continue
        
        airfoil = parts[0]
        re = float(parts[1].replace('Re', ''))
        aoa = float(parts[2].replace('AoA', ''))
        
        # Find forceCoeffs file
        # typically: postProcessing/forceCoeffs1/0/forceCoeffs.dat
        force_file = case_dir / "postProcessing" / "forceCoeffs1" / "0" / "forceCoeffs.dat"
        if not force_file.exists():
            # Check for other time directories if 0 is not there
            pp_dir = case_dir / "postProcessing" / "forceCoeffs1"
            if pp_dir.exists():
                dat_files = list(pp_dir.glob("*/forceCoeffs.dat"))
                if dat_files:
                    force_file = dat_files[-1] # Take the latest
                else:
                    continue
            else:
                continue

        # Read the last line of the data file
        try:
            with open(force_file, 'r') as f:
                lines = f.readlines()
                # Skip header lines starting with #
                data_lines = [l for l in lines if not l.strip().startswith('#')]
                if not data_lines: continue
                
                last_line = data_lines[-1].split()
                # OpenFOAM forceCoeffs format (typical):
                # Time Cd Cl Cm Roll Pitch Yaw
                if len(last_line) >= 3:
                    cd = float(last_line[1])
                    cl = float(last_line[2])
                    cm = float(last_line[3]) if len(last_line) > 3 else 0.0
                    
                    results.append({
                        "airfoil": airfoil,
                        "Re": re,
                        "aoa_deg": aoa,
                        "cl": cl,
                        "cd": cd,
                        "cm": cm
                    })
        except Exception as e:
            print(f"Error parsing {force_file}: {e}")

    if results:
        df = pd.DataFrame(results)
        df = df.sort_values(['airfoil', 'Re', 'aoa_deg'])
        out_path = Path("openfoam/polar_summary.csv")
        df.to_csv(out_path, index=False)
        print(f"Saved polar summary to {out_path}")
    else:
        print("No results found to extract.")

if __name__ == "__main__":
    extract_polars()
