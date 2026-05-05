import numpy as np
import sys
from pathlib import Path

# Add script dir to path for airfoil_utils
sys.path.append(str(Path(__file__).parent))
from airfoil_utils import naca4

def rotate_pt(pt, angle_deg):
    angle_rad = np.radians(angle_deg)
    c, s = np.cos(angle_rad), np.sin(angle_rad)
    return np.array([
        pt[0] * c - pt[1] * s,
        pt[0] * s + pt[1] * c,
        pt[2]
    ])

def generate_rotor_stl(filename, ls_id="LS_02"):
    """
    Generates a 3D STL for a 2-blade rotor.
    LS_02 parameters: NACA 0018, R=250mm, r0=44mm, c=70mm, pitch=8deg, untapered, untwisted.
    Hub: R=44mm, H=35mm.
    """
    # Parameters (all in meters)
    R_tip = 0.250
    R_hub = 0.044
    Chord = 0.070
    Pitch_deg = 8.0
    Hub_H = 0.035
    
    airfoil_pts_2d = naca4("0018", n_points=50)
    # Scale and center (NACA formula is [0, 1])
    # Typically chord line is on X axis. 
    # Center chord at 25% for rotation if needed, but let's just use LE at X=0 for now.
    airfoil_pts_2d[:, 0] *= Chord
    airfoil_pts_2d[:, 1] *= Chord
    
    # Rotate by pitch angle
    angle_rad = np.radians(-Pitch_deg) # Negative for nose-up in standard BEMT coordinates? 
    # Actually, let's just use Pitch_deg and be consistent.
    c, s = np.cos(angle_rad), np.sin(angle_rad)
    x = airfoil_pts_2d[:, 0]
    y = airfoil_pts_2d[:, 1]
    airfoil_pts_2d[:, 0] = x * c - y * s
    airfoil_pts_2d[:, 1] = x * s + y * c

    n_span = 20
    span_stations = np.linspace(R_hub, R_tip, n_span)
    
    facets = []
    
    def add_facet(p1, p2, p3):
        # Calculate normal
        v1 = p2 - p1
        v2 = p3 - p1
        n = np.cross(v1, v2)
        mag = np.linalg.norm(n)
        if mag > 0: n /= mag
        facets.append((n, p1, p2, p3))

    for b in [0, 180]: # Two blades
        for i in range(len(span_stations) - 1):
            r1 = span_stations[i]
            r2 = span_stations[i+1]
            
            for j in range(len(airfoil_pts_2d) - 1):
                # 4 corners of a panel on the blade surface
                # Local coords: X is chordwise, Y is thickness, Z is spanwise (r)
                # We need to map this to Global: Z is hub axis?
                # Let's say: 
                # Global Z = Hub axis
                # Global X = Radial direction
                # Global Y = Rotation direction
                
                def map_pt(local_pt, r, blade_angle):
                    # local_pt: [x_chord, y_thick]
                    # r: spanwise position
                    # Rotate local around Hub Axis (Global Z)
                    p = np.array([r, local_pt[0], local_pt[1]]) # [Radial, Tangential, Vertical]
                    # Rotate by blade_angle around Z
                    return rotate_pt(p, blade_angle)

                p1 = map_pt(airfoil_pts_2d[j], r1, b)
                p2 = map_pt(airfoil_pts_2d[j+1], r1, b)
                p3 = map_pt(airfoil_pts_2d[j], r2, b)
                p4 = map_pt(airfoil_pts_2d[j+1], r2, b)
                
                add_facet(p1, p2, p3)
                add_facet(p2, p4, p3)
                
    # Hub (Cylinder)
    n_theta = 40
    theta = np.linspace(0, 360, n_theta)
    for i in range(len(theta) - 1):
        t1, t2 = theta[i], theta[i+1]
        def cyl_pt(t, z):
            tr = np.radians(t)
            return np.array([R_hub * np.cos(tr), R_hub * np.sin(tr), z])
        
        z_bot, z_top = -Hub_H/2, Hub_H/2
        p1 = cyl_pt(t1, z_bot)
        p2 = cyl_pt(t2, z_bot)
        p3 = cyl_pt(t1, z_top)
        p4 = cyl_pt(t2, z_top)
        
        add_facet(p1, p2, p3)
        add_facet(p2, p4, p3)
        # Caps
        add_facet(np.array([0,0,z_bot]), p2, p1)
        add_facet(np.array([0,0,z_top]), p1, p3) # Fix orientation later

    with open(filename, 'w') as f:
        f.write(f"solid {ls_id}\n")
        for n, p1, p2, p3 in facets:
            f.write(f"  facet normal {n[0]} {n[1]} {n[2]}\n    outer loop\n")
            f.write(f"      vertex {p1[0]} {p1[1]} {p1[2]}\n")
            f.write(f"      vertex {p2[0]} {p2[1]} {p2[2]}\n")
            f.write(f"      vertex {p3[0]} {p3[1]} {p3[2]}\n")
            f.write("    endloop\n  endfacet\n")
        f.write(f"endsolid {ls_id}\n")

if __name__ == "__main__":
    out_path = Path("openfoam/scripts/rotor_3d_ls02.stl")
    generate_rotor_stl(out_path)
    print(f"Generated 3D rotor STL: {out_path}")
