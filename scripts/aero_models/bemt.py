# bemt.py
"""
BEMT hover solver module.
Updated with Local Inflow and Prandtl Tip/Root Loss factors.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Tuple, List, Optional

import numpy as np
import pandas as pd

@dataclass
class RotorConfig:
    # Environment
    rho: float = 1.204      # kg/m^3 (Standard air)
    mu: float = 1.81e-5     # Pa*s

    # Rotor geometry
    B: int = 2
    R: float = 0.25
    r_root_cutout: float = 0.044
    c_root: float = 0.07
    taper_ratio: float = 0.6  # c_tip/c_root

    # Twist (linear from root cutout to tip)
    twist_deg: float = -5.0

    V_inf: float = 0.0

    # Discretization
    n_radial: int = 60

    # Solver
    vi_init: float = 3.0
    vi_tol: float = 1e-4
    vi_max_iter: int = 100
    relax: float = 0.2  # Reduced relaxation for local stability

def _linear_extrap_1d(x: np.ndarray, y: np.ndarray, xq: float) -> float:
    if xq <= x[0]:
        if len(x) >= 2:
            m = (y[1] - y[0]) / (x[1] - x[0])
            return float(y[0] + m * (xq - x[0]))
        return float(y[0])
    if xq >= x[-1]:
        if len(x) >= 2:
            m = (y[-1] - y[-2]) / (x[-1] - x[-2])
            return float(y[-1] + m * (xq - x[-1]))
        return float(y[-1])

    i = np.searchsorted(x, xq) - 1
    x0, x1 = x[i], x[i + 1]
    y0, y1 = y[i], y[i + 1]
    t = (xq - x0) / (x1 - x0)
    return float(y0 + t * (y1 - y0))

class Polar2D:
    def __init__(self, df_airfoil: pd.DataFrame):
        self.aoa_min = float(df_airfoil["aoa_deg"].min())
        self.aoa_max = float(df_airfoil["aoa_deg"].max())
        self.re_min = float(df_airfoil["Re"].min())
        self.re_max = float(df_airfoil["Re"].max())

        self._groups: Dict[float, pd.DataFrame] = {}
        for Re_val, g in df_airfoil.groupby("Re"):
            gg = g.sort_values("aoa_deg").dropna(subset=["aoa_deg", "cl", "cd", "cm"])
            if len(gg) >= 3:
                self._groups[float(Re_val)] = gg

        self._Re_levels = np.array(sorted(self._groups.keys()), dtype=float)

    def _interp_at_Re(self, Re_level: float, aoa_deg: float) -> Tuple[float, float, float]:
        g = self._groups[Re_level]
        a = g["aoa_deg"].to_numpy(dtype=float)
        cl = g["cl"].to_numpy(dtype=float)
        cd = g["cd"].to_numpy(dtype=float)
        cm = g["cm"].to_numpy(dtype=float)
        return (
            _linear_extrap_1d(a, cl, aoa_deg),
            _linear_extrap_1d(a, cd, aoa_deg),
            _linear_extrap_1d(a, cm, aoa_deg),
        )

    def eval(self, Re_q: float, aoa_deg_q: float) -> Tuple[float, float, float, bool, bool]:
        re_clamped = False
        aoa_clamped = False
        Re = float(Re_q)
        aoa = float(aoa_deg_q)

        if Re < self.re_min: Re = self.re_min; re_clamped = True
        elif Re > self.re_max: Re = self.re_max; re_clamped = True

        if aoa < self.aoa_min: aoa = self.aoa_min; aoa_clamped = True
        elif aoa > self.aoa_max: aoa = self.aoa_max; aoa_clamped = True

        if len(self._Re_levels) == 1:
            cl, cd, cm = self._interp_at_Re(float(self._Re_levels[0]), aoa)
            return cl, cd, cm, re_clamped, aoa_clamped

        if Re <= self._Re_levels[0]:
            cl, cd, cm = self._interp_at_Re(float(self._Re_levels[0]), aoa)
            return cl, cd, cm, re_clamped, aoa_clamped
        if Re >= self._Re_levels[-1]:
            cl, cd, cm = self._interp_at_Re(float(self._Re_levels[-1]), aoa)
            return cl, cd, cm, re_clamped, aoa_clamped

        j = np.searchsorted(self._Re_levels, Re) - 1
        Re0, Re1 = float(self._Re_levels[j]), float(self._Re_levels[j + 1])
        t = (Re - Re0) / (Re1 - Re0)
        cl0, cd0, cm0 = self._interp_at_Re(Re0, aoa)
        cl1, cd1, cm1 = self._interp_at_Re(Re1, aoa)
        return (float(cl0 + t * (cl1 - cl0)), float(cd0 + t * (cd1 - cd0)), float(cm0 + t * (cm1 - cm0)), re_clamped, aoa_clamped)

class BEMTSolver:
    def __init__(self, config: RotorConfig, polar: Polar2D):
        self.cfg = config
        self.polar = polar

    def chord_distribution(self, r: np.ndarray) -> np.ndarray:
        s = np.clip((r - self.cfg.r_root_cutout) / (self.cfg.R - self.cfg.r_root_cutout), 0.0, 1.0)
        return self.cfg.c_root + s * (self.cfg.c_root * self.cfg.taper_ratio - self.cfg.c_root)

    def twist_distribution_deg(self, r: np.ndarray) -> np.ndarray:
        s = np.clip((r - self.cfg.r_root_cutout) / (self.cfg.R - self.cfg.r_root_cutout), 0.0, 1.0)
        return s * self.cfg.twist_deg

    def prandtl_loss(self, r: float, vi: float, omega: float) -> float:
        """Prandtl tip and root loss factor."""
        if vi <= 0 or omega <= 0:
            return 1.0
        
        phi = math.atan2(self.cfg.V_inf + vi, omega * r)
        if phi <= 0: return 1.0
        
        sin_phi = math.sin(phi)
        
        # Tip loss
        f_tip = (self.cfg.B / 2.0) * (self.cfg.R - r) / (r * sin_phi)
        F_tip = (2.0 / math.pi) * math.acos(max(0, min(1, math.exp(-max(0, f_tip)))))
        
        # Root loss
        f_root = (self.cfg.B / 2.0) * (r - self.cfg.r_root_cutout) / (self.cfg.r_root_cutout * sin_phi)
        F_root = (2.0 / math.pi) * math.acos(max(0, min(1, math.exp(-max(0, f_root)))))
        
        return max(0.01, F_tip * F_root)

    def solve_element(self, r: float, dr: float, omega: float, collective_deg: float) -> Tuple[float, float, float]:
        """Solves for local vi at a radial station."""
        vi = self.cfg.vi_init
        c = self.chord_distribution(np.array([r]))[0]
        theta_deg = collective_deg + self.twist_distribution_deg(np.array([r]))[0]
        
        converged = False
        for _ in range(self.cfg.vi_max_iter):
            phi = math.atan2(self.cfg.V_inf + vi, omega * r)
            W = math.sqrt((omega * r)**2 + (self.cfg.V_inf + vi)**2)
            alpha_deg = theta_deg - math.degrees(phi)
            Re = self.cfg.rho * W * c / self.cfg.mu
            
            cl, cd, _, _, _ = self.polar.eval(Re, alpha_deg)
            
            # Blade Element Thrust per unit span
            dT_be_dr = 0.5 * self.cfg.rho * W**2 * self.cfg.B * c * (cl * math.cos(phi) - cd * math.sin(phi))
            
            # Prandtl Loss (added epsilon to avoid singularity)
            F = self.prandtl_loss(r, vi, omega)
            F = max(0.01, F) 
            
            # Momentum Theory Thrust per unit span: dT = 4 * pi * r * rho * vi * (Vinf + vi) * F
            # We solve for vi_target that matches dT_be_dr
            term = dT_be_dr / (4.0 * math.pi * r * self.cfg.rho * F)
            
            # Quadratic solver for vi^2 + Vinf*vi - term = 0
            if term < 0:
                vi_target = 0.0 # Cannot have negative induced velocity in this model
            else:
                vi_target = (-self.cfg.V_inf + math.sqrt(self.cfg.V_inf**2 + 4.0 * term)) / 2.0
            
            if abs(vi_target - vi) < self.cfg.vi_tol:
                vi = vi_target
                converged = True
                break
                
            # Adaptive relaxation: if it's oscillating, reduce relaxation
            vi = (1.0 - self.cfg.relax) * vi + self.cfg.relax * vi_target
            
        # Final forces at converged vi
        phi = math.atan2(self.cfg.V_inf + vi, omega * r)
        W = math.sqrt((omega * r)**2 + (self.cfg.V_inf + vi)**2)
        alpha_deg = theta_deg - math.degrees(phi)
        Re = self.cfg.rho * W * c / self.cfg.mu
        cl, cd, _, _, _ = self.polar.eval(Re, alpha_deg)
        
        q = 0.5 * self.cfg.rho * W**2
        dT = self.cfg.B * (q * c * (cl * math.cos(phi) - cd * math.sin(phi))) * dr
        dQ = self.cfg.B * (q * c * (cl * math.sin(phi) + cd * math.cos(phi))) * r * dr
        
        # Force thrust to zero if we are at the very tip/root and Prandtl says so
        F_final = self.prandtl_loss(r, vi, omega)
        if F_final < 0.02:
            dT *= (F_final / 0.02)
            dQ *= (F_final / 0.02)
        
        return dT, dQ, vi

    def solve(self, collective_deg: float, rpm: float, return_detailed: bool = False) -> Dict[str, any] | Tuple[Dict[str, any], pd.DataFrame]:
        omega = 2.0 * math.pi * rpm / 60.0
        r_vals = np.linspace(self.cfg.r_root_cutout, self.cfg.R, self.cfg.n_radial)
        dr = (self.cfg.R - self.cfg.r_root_cutout) / self.cfg.n_radial
        
        total_T = 0.0
        total_Q = 0.0
        vis = []
        
        detailed_data = []
        
        for r in r_vals:
            dT, dQ, vi = self.solve_element(r, dr, omega, collective_deg)
            total_T += dT
            total_Q += dQ
            vis.append(vi)
            
            if return_detailed:
                # Recalculate local parameters for detailed output
                c = self.chord_distribution(np.array([r]))[0]
                theta_deg = collective_deg + self.twist_distribution_deg(np.array([r]))[0]
                phi = math.atan2(self.cfg.V_inf + vi, omega * r)
                W = math.sqrt((omega * r)**2 + (self.cfg.V_inf + vi)**2)
                alpha_deg = theta_deg - math.degrees(phi)
                Re = self.cfg.rho * W * c / self.cfg.mu
                cl, cd, cm, _, _ = self.polar.eval(Re, alpha_deg)
                
                detailed_data.append({
                    "r": r,
                    "r_R": r / self.cfg.R,
                    "dr": dr,
                    "chord": c,
                    "theta_deg": theta_deg,
                    "phi_deg": math.degrees(phi),
                    "alpha_deg": alpha_deg,
                    "vi": vi,
                    "Re": Re,
                    "cl": cl,
                    "cd": cd,
                    "cm": cm,
                    "dT_dr": dT / dr,
                    "dQ_dr": dQ / dr,
                    "dL_dr": (0.5 * self.cfg.rho * W**2 * self.cfg.B * c * cl),
                    "dD_dr": (0.5 * self.cfg.rho * W**2 * self.cfg.B * c * cd)
                })
        
        P = total_Q * omega
        tip_speed = omega * self.cfg.R
        A = math.pi * self.cfg.R**2
        
        # Figure of Merit
        if total_T > 0 and P > 0:
            FM = (total_T**1.5 / (math.sqrt(2.0 * self.cfg.rho * A) * P))
        else:
            FM = 0.0
            
        summary = {
            "collective_deg": collective_deg, "rpm": rpm, "T_N": total_T, "Q_Nm": total_Q, "P_W": P,
            "CT": total_T / (self.cfg.rho * A * tip_speed**2), "CP": P / (self.cfg.rho * A * tip_speed**3),
            "FM": FM, "vi_avg": np.mean(vis)
        }
        
        if return_detailed:
            return summary, pd.DataFrame(detailed_data)
        
        return summary
