import numpy as np

def naca4(number, n_points=100):
    """NACA 4-digit airfoil generator."""
    m = int(number[0]) / 100.0
    p = int(number[1]) / 10.0
    t = int(number[2:]) / 100.0
    
    x = np.linspace(0, 1, n_points)
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1015 * x**4)
    
    if p == 0:
        yc = np.zeros_like(x)
        dyc_dx = np.zeros_like(x)
    else:
        yc = np.where(x <= p, 
                      m / p**2 * (2 * p * x - x**2), 
                      m / (1 - p)**2 * ((1 - 2 * p) + 2 * p * x - x**2))
        dyc_dx = np.where(x <= p, 
                          2 * m / p**2 * (p - x), 
                          2 * m / (1 - p)**2 * (p - x))
    
    theta = np.arctan(dyc_dx)
    xu = x - yt * np.sin(theta)
    yu = yc + yt * np.cos(theta)
    xl = x + yt * np.sin(theta)
    yl = yc - yt * np.cos(theta)
    
    return np.vstack((np.concatenate([xu[::-1], xl[1:]]), 
                      np.concatenate([yu[::-1], yl[1:]]))).T

def elli_airfoil(max_camb=0.0, t_bar=0.18, n_points=100):
    """
    Elliptical airfoil generator based on the parametric curves from asset file.
    t_bar is thickness ratio (e.g. 0.18 for 18%).
    max_camb is maximum camber (e.g. 0.045 for elli4518).
    """
    t = np.linspace(0, 1, n_points)
    
    # Camber line and thickness part from the formulas
    # y_c = 4 * max_camb * (t - t^2)
    # y_t = t_bar * sqrt(t - t^2)
    
    # In the formulas, x is centered at -0.25 relative to the chord? 
    # Let's normalize to standard [0, 1] chord.
    # The formulas use: x = -0.25 + t ... 
    # We will just use t as the chordwise variable for simplicity and normalize.
    
    dyc_dt = 4 * max_camb * (1 - 2 * t)
    theta = np.arctan(dyc_dt)
    
    yt = t_bar * np.sqrt(t - t**2)
    
    # Upper
    xu = t - yt * np.sin(theta)
    yu = 4 * max_camb * (t - t**2) + yt * np.cos(theta)
    
    # Lower
    xl = t + yt * np.sin(theta)
    yl = 4 * max_camb * (t - t**2) - yt * np.cos(theta)
    
    # Combine
    return np.vstack((np.concatenate([xu[::-1], xl[1:]]), 
                      np.concatenate([yu[::-1], yl[1:]]))).T

def save_coords(airfoil_pts, filename):
    np.savetxt(filename, airfoil_pts, fmt='%10.6f')

def export_stl_2d(airfoil_pts, filename, depth=0.01):
    """Simple extrusion of 2D points into a 3D STL."""
    with open(filename, 'w') as f:
        f.write("solid airfoil\n")
        for i in range(len(airfoil_pts) - 1):
            p1 = airfoil_pts[i]
            p2 = airfoil_pts[i+1]
            # Front face (Z+)
            # We don't actually need the caps for 2D OpenFOAM (empty BCs), 
            # but for snappyHexMesh we need a watertight solid.
            
            # Surface facets (the extrusion edges)
            # Triangle 1
            f.write(f"  facet normal 0 0 0\n    outer loop\n") # Normal calculated by OF usually
            f.write(f"      vertex {p1[0]} {p1[1]} {depth/2}\n")
            f.write(f"      vertex {p2[0]} {p2[1]} {depth/2}\n")
            f.write(f"      vertex {p1[0]} {p1[1]} {-depth/2}\n")
            f.write("    endloop\n  endfacet\n")
            # Triangle 2
            f.write(f"  facet normal 0 0 0\n    outer loop\n")
            f.write(f"      vertex {p2[0]} {p2[1]} {depth/2}\n")
            f.write(f"      vertex {p2[0]} {p2[1]} {-depth/2}\n")
            f.write(f"      vertex {p1[0]} {p1[1]} {-depth/2}\n")
            f.write("    endloop\n  endfacet\n")
        f.write("endsolid airfoil\n")
