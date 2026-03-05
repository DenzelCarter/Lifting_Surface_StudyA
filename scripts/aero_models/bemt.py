# bemt.py
"""
BEMT hover solver module.
Refactored for modular use.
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
    # twist_deg = twist_tip - twist_root
    twist_deg: float = -5.0

    V_inf: float = 0.0

    # Discretization
    n_radial: int = 60

    # Solver
    vi_init: float = 3.0
    vi_tol: float = 1e-4
    vi_max_iter: int = 80
    relax: float = 0.35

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

    def blade_element_forces(self, r: np.ndarray, dr: float, omega: float, vi: float, collective_deg: float) -> Dict:
        c = self.chord_distribution(r)
        theta_deg = collective_deg + self.twist_distribution_deg(r)
        Vt, Va = omega * r, self.cfg.V_inf + vi
        W = np.sqrt(Vt**2 + Va**2)
        phi = np.arctan2(Va, Vt)
        alpha_req = theta_deg - np.degrees(phi)
        Re_req = self.cfg.rho * W * c / self.cfg.mu
        
        cl, cd = np.empty_like(r), np.empty_like(r)
        re_clamped, aoa_clamped = np.zeros_like(r, dtype=bool), np.zeros_like(r, dtype=bool)
        for i in range(len(r)):
            cl[i], cd[i], _, re_c, aoa_c = self.polar.eval(Re_req[i], alpha_req[i])
            re_clamped[i], aoa_clamped[i] = re_c, aoa_c

        q = 0.5 * self.cfg.rho * W**2
        dT = self.cfg.B * (q * c * (cl * np.cos(phi) - cd * np.sin(phi))) * dr
        dQ = self.cfg.B * (q * c * (cl * np.sin(phi) + cd * np.cos(phi))) * r * dr
        return {"T": np.sum(dT), "Q": np.sum(dQ), "alpha": alpha_req, "Re": Re_req, "cfr": np.mean(re_clamped), "cfa": np.mean(aoa_clamped)}

    def solve(self, collective_deg: float, rpm: float) -> Dict[str, float]:
        omega = 2.0 * math.pi * rpm / 60.0
        r = np.linspace(self.cfg.r_root_cutout, self.cfg.R, self.cfg.n_radial)
        dr = (self.cfg.R - self.cfg.r_root_cutout) / self.cfg.n_radial
        vi = self.cfg.vi_init
        for _ in range(self.cfg.vi_max_iter):
            res = self.blade_element_forces(r, dr, omega, vi, collective_deg)
            vi_target = 0.5 * (-self.cfg.V_inf + math.sqrt(max(self.cfg.V_inf**2 + 2.0 * max(res["T"], 0.0) / (self.cfg.rho * math.pi * self.cfg.R**2), 0.0)))
            if abs(vi_target - vi) < self.cfg.vi_tol: break
            vi = (1.0 - self.cfg.relax) * vi + self.cfg.relax * vi_target
        
        P = res["Q"] * omega
        tip_speed = omega * self.cfg.R
        A = math.pi * self.cfg.R**2
        return {
            "collective_deg": collective_deg, "rpm": rpm, "T_N": res["T"], "Q_Nm": res["Q"], "P_W": P,
            "CT": res["T"] / (self.cfg.rho * A * tip_speed**2), "CP": P / (self.cfg.rho * A * tip_speed**3),
            "FM": (res["T"]**1.5 / (math.sqrt(2.0 * self.cfg.rho * A) * P)) if res["T"] > 0 and P > 0 else 0.0,
            "alpha_min": np.min(res["alpha"]), "alpha_max": np.max(res["alpha"]),
            "Re_min": np.min(res["Re"]), "Re_max": np.max(res["Re"]),
            "clamp_frac_any": max(res["cfr"], res["cfa"])
        }
