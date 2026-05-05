import sys
from pathlib import Path
import os

# Add current dir to path to import airfoil_utils
script_dir = Path(__file__).parent
sys.path.append(str(script_dir))

from airfoil_utils import naca4, elli_airfoil, export_stl_2d

def generate_all():
    stl_dir = script_dir / "airfoil_stls"
    os.makedirs(stl_dir, exist_ok=True)
    
    # Depth should be larger than blockMesh depth (0.02) to avoid Z-refinement issues
    # Using 0.1m ensures it spans well beyond the [-0.01, 0.01] range.
    depth = 0.1
    
    print(f"Generating STLs with depth={depth} in {stl_dir}...")
    
    # 1. NACA 0018
    print("Generating naca0018.stl...")
    pts_naca = naca4("0018", n_points=100)
    export_stl_2d(pts_naca, stl_dir / "naca0018.stl", depth=depth)
    
    # 2. ELLI 0018 (Symmetric)
    print("Generating elli0018.stl...")
    pts_elli0018 = elli_airfoil(max_camb=0.0, t_bar=0.18, n_points=100)
    export_stl_2d(pts_elli0018, stl_dir / "elli0018.stl", depth=depth)
    
    # 3. ELLI 4518 (Cambered)
    print("Generating elli4518.stl...")
    pts_elli4518 = elli_airfoil(max_camb=0.045, t_bar=0.18, n_points=100)
    export_stl_2d(pts_elli4518, stl_dir / "elli4518.stl", depth=depth)
    
    print("Done.")

if __name__ == "__main__":
    generate_all()
