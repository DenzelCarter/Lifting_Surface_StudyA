import numpy as np
import os

def generate_naca00xx(thickness_ratio=0.18, n_points=200):
    """Generates coordinates for a NACA 00XX airfoil."""
    x = np.linspace(0, 1, n_points)
    # NACA 00XX formula
    y_t = 5 * thickness_ratio * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1015 * x**4)
    
    # Upper and lower surfaces
    upper = np.vstack((x, y_t)).T
    lower = np.vstack((x[::-1], -y_t[::-1])).T
    
    # Combine (trailing edge to leading edge to trailing edge)
    airfoil = np.vstack((upper, lower[1:]))
    return airfoil

def export_stl(airfoil_pts, filename, depth=0.1):
    """Exports the 2D airfoil coordinates as a 3D STL file (extruded in Z)."""
    with open(filename, 'w') as f:
        f.write("solid airfoil\n")
        for i in range(len(airfoil_pts) - 1):
            p1 = airfoil_pts[i]
            p2 = airfoil_pts[i+1]
            
            # Side face (front)
            f.write(f"  facet normal 0 0 1\n    outer loop\n")
            f.write(f"      vertex {p1[0]} {p1[1]} {depth/2}\n")
            f.write(f"      vertex {p2[0]} {p2[1]} {depth/2}\n")
            f.write(f"      vertex {p1[0]} {p1[1]} {-depth/2}\n")
            f.write("    endloop\n  endfacet\n")
            
            # Side face (back)
            f.write(f"  facet normal 0 0 -1\n    outer loop\n")
            f.write(f"      vertex {p1[0]} {p1[1]} {-depth/2}\n")
            f.write(f"      vertex {p2[0]} {p2[1]} {depth/2}\n")
            f.write(f"      vertex {p2[0]} {p2[1]} {-depth/2}\n")
            f.write("    endloop\n  endfacet\n")
            
        f.write("endsolid airfoil\n")

# Main execution
airfoil_data = generate_naca00xx(0.18)
os.makedirs('data/raw/polars', exist_ok=True)
np.savetxt('data/raw/polars/naca0018_coords.txt', airfoil_data, header='X Y')

# Setup a new case directory for NACA 0018
case_path = 'cfd_runs/naca0018'
tri_surface_path = os.path.join(case_path, 'constant', 'triSurface')
os.makedirs(tri_surface_path, exist_ok=True)

# Export the STL for snappyHexMesh
stl_filename = os.path.join(tri_surface_path, 'naca0018.stl')
export_stl(airfoil_data, stl_filename)
print(f"NACA 0018 STL exported to {stl_filename}")
