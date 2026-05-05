#!/usr/bin/env python3
"""
Sets up a sweep of 2D OpenFOAM simulations for airfoil polar generation.
Iterates over Airfoils, Reynolds Numbers, and Angles of Attack.
"""

import os
import shutil
import numpy as np
from pathlib import Path

def setup_sweep():
    # Configuration
    airfoils = ["naca0018", "elli0018", "elli4518"]
    res = [100000, 300000, 500000]
    aoas = np.arange(-5, 21, 1) # -5 to 20 deg
    
    base_dir = Path("openfoam")
    template_dir = base_dir / "naca0018_2d"
    output_base = base_dir / "polar_runs"
    stl_dir = base_dir / "scripts" / "airfoil_stls"
    
    if not template_dir.exists():
        print(f"Error: Template directory {template_dir} not found.")
        return

    # Constants for Re calculation (Air at 20C)
    rho = 1.204
    mu = 1.81e-5
    chord = 1.0 # Assuming mesh is normalized to 1m chord
    
    run_list = []

    for airfoil in airfoils:
        for re in res:
            # Calculate velocity for this Re
            # Re = rho * U * L / mu => U = Re * mu / (rho * L)
            U_mag = re * mu / (rho * chord)
            
            for aoa in aoas:
                case_name = f"{airfoil}_Re{re}_AoA{aoa}"
                case_dir = output_base / case_name
                
                if case_dir.exists():
                    shutil.rmtree(case_dir)
                
                # Copy template (excluding large mesh/postprocessing files)
                # For a sweep, we often want to share the mesh if the airfoil is the same.
                # But here we have different airfoils, so we need different snappyHexMesh runs.
                
                # Copy system, constant, 0, and Allrun
                os.makedirs(case_dir)
                for item in ["system", "constant", "0", "Allrun"]:
                    src = template_dir / item
                    if src.exists():
                        if src.is_dir():
                            shutil.copytree(src, case_dir / item)
                        else:
                            shutil.copy(src, case_dir / item)
                
                # 1. Update STL
                case_stl_dir = case_dir / "constant" / "triSurface"
                os.makedirs(case_stl_dir, exist_ok=True)
                shutil.copy(stl_dir / f"{airfoil}.stl", case_stl_dir / f"{airfoil}.stl")
                
                # Update snappyHexMeshDict to point to the new STL name
                snappy_file = case_dir / "system" / "snappyHexMeshDict"
                if snappy_file.exists():
                    content = snappy_file.read_text()
                    # Replace template STL name with current airfoil name
                    # (Assuming template uses 'naca0018.stl')
                    new_content = content.replace("naca0018.stl", f"{airfoil}.stl")
                    new_content = new_content.replace("naca0018", airfoil)
                    snappy_file.write_text(new_content)

                # 2. Update 0/U
                aoa_rad = np.radians(aoa)
                Ux = U_mag * np.cos(aoa_rad)
                Uy = U_mag * np.sin(aoa_rad)
                
                u_file = case_dir / "0" / "U"
                if u_file.exists():
                    lines = u_file.read_text().splitlines()
                    new_lines = []
                    for line in lines:
                        if "internalField" in line and "uniform" in line:
                            new_lines.append(f"internalField   uniform ({Ux:.6f} {Uy:.6f} 0);")
                        else:
                            new_lines.append(line)
                    u_file.write_text("\n".join(new_lines))
                
                # 3. Update forceCoeffs in controlDict
                cd_file = case_dir / "system" / "controlDict"
                if cd_file.exists():
                    content = cd_file.read_text()
                    # Calculate directions
                    # Drag is parallel to velocity, Lift is perpendicular
                    # U = (Ux, Uy, 0)
                    # dragDir = (Ux/Umag, Uy/Umag, 0)
                    # liftDir = (-Uy/Umag, Ux/Umag, 0)
                    
                    dx, dy = Ux / U_mag, Uy / U_mag
                    lx, ly = -dy, dx
                    
                    content = content.replace("magUInf         10;", f"magUInf         {U_mag:.6f};")
                    content = content.replace("dragDir         (1 0 0);", f"dragDir         ({dx:.6f} {dy:.6f} 0);")
                    content = content.replace("liftDir         (0 1 0);", f"liftDir         ({lx:.6f} {ly:.6f} 0);")
                    content = content.replace("rhoInf          1.225;", f"rhoInf          {rho:.6f};")
                    
                    cd_file.write_text(content)
                
                run_list.append(case_name)

    # Generate a master run script
    with open(output_base / "run_all.sh", 'w') as f:
        f.write("#!/bin/bash\n")
        f.write("set -e\n")
        for name in run_list:
            f.write(f"echo 'Running {name}...'\n")
            f.write(f"cd {name}\n")
            # Run mesh generation and solver
            f.write("./Allrun > log.run 2>&1\n")
            f.write("cd ..\n")
            
    print(f"Setup {len(run_list)} cases in {output_base}")

if __name__ == "__main__":
    setup_sweep()
