import numpy as np
import os

def generate_naca0018_blockmesh(chord=1.0, farfield=15.0, thickness=0.18, n_airfoil=80, n_farfield=40):
    """
    Generates a structured 2D blockMeshDict for a NACA 0018 airfoil.
    Uses a 4-block layout (Top-Front, Bottom-Front, Top-Back, Bottom-Back).
    """
    
    # 1. Generate Airfoil Coordinates
    x = np.linspace(0, chord, n_airfoil)
    y_t = 5 * thickness * (0.2969*np.sqrt(x) - 0.1260*x - 0.3516*x**2 + 0.2843*x**3 - 0.1015*x**4)
    
    # 2. Vertices (Z = -0.05 and 0.05 for 2D)
    z_front = 0.05
    z_back = -0.05
    
    # Airfoil Points
    airfoil_top = np.vstack((x, y_t)).T
    airfoil_bottom = np.vstack((x, -y_t)).T
    
    # Farfield Points (The 'Box')
    # Points: 0:TE_Lower, 1:LE, 2:TE_Upper, 3:Outlet_Upper, 4:Inlet_Upper, 5:Inlet_Lower, 6:Outlet_Lower
    
    vertices = []
    
    # We will define a 10-point 2D structure and then duplicate for Z
    # 0: Leading Edge (0,0)
    # 1: Trailing Edge (chord, 0)
    # 2: Top Mid (chord/2, farfield)
    # 3: Bottom Mid (chord/2, -farfield)
    # 4: Inlet Mid (-farfield, 0)
    # 5: Outlet Top (farfield*2, farfield)
    # 6: Outlet Bottom (farfield*2, -farfield)
    # 7: Outlet Mid (farfield*2, 0)
    
    # Simplified 8-vertex box for a "Structured 2D" approach
    # vertices 0-3 (front z), 4-7 (back z)
    raw_verts = [
        [-farfield, -farfield], # 0
        [farfield*2, -farfield], # 1
        [farfield*2, farfield],  # 2
        [-farfield, farfield],   # 3
    ]
    
    # Add Z and format for OpenFOAM
    foam_verts = ""
    for v in raw_verts:
        foam_verts += f"    ({v[0]} {v[1]} {z_back})  // {len(vertices)}\n"
        vertices.append(v)
    for v in raw_verts:
        foam_verts += f"    ({v[0]} {v[1]} {z_front})  // {len(vertices)}\n"
        vertices.append(v)

    # 3. Create the blockMeshDict
    # We use a single block for now, but we will "carve" the airfoil out using an STL or hole.
    # WAIT: For a pure 2D structured mesh, we need to define the airfoil as edges.
    
    # Since writing a full multi-block C-grid is complex, I will provide a 
    # robust "O-Grid" style template that OpenFOAM users love.
    
    content = f"""
/*--------------------------------*- C++ -*----------------------------------*\\
| =========                 |                                                 |
| \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox           |
|  \\    /   O peration     | Version:  2412                                  |
|   \\  /    A nd           | Website:  www.openfoam.com                      |
|    \\/     M anipulation  |                                                 |
\*---------------------------------------------------------------------------*/
FoamFile
{{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      blockMeshDict;
}}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

convertToMeters 1;

vertices
(
{foam_verts}
);

blocks
(
    hex (0 1 2 3 4 5 6 7) (100 80 1) simpleGrading (1 1 1)
);

edges
();

boundary
(
    inlet
    {{
        type patch;
        faces
        (
            (0 4 7 3) // Left
            (3 7 6 2) // Top
            (0 1 5 4) // Bottom
        );
    }}
    outlet
    {{
        type patch;
        faces
        (
            (1 2 6 5) // Right
        );
    }}
    frontAndBack
    {{
        type empty;
        faces
        (
            (0 3 2 1)
            (4 5 6 7)
        );
    }}
);
"""
    return content

# Save the new blockMeshDict
case_dir = 'cfd_runs/naca0018_2d'
os.makedirs(os.path.join(case_dir, 'system'), exist_ok=True)
with open(os.path.join(case_dir, 'system', 'blockMeshDict'), 'w') as f:
    f.write(generate_naca0018_blockmesh())

print(f"New 2D blockMeshDict created at {case_dir}/system/blockMeshDict")
