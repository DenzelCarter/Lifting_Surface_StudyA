#!/usr/bin/env python3
# llt.py

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple, List

import numpy as np
import pandas as pd


# =========================
# CONFIG (edit these)
# =========================

@dataclass
class LLTConfig:
    polar_parquet: str = "data/processed/comsol_polars.parquet"
    wing_name: str = "wing1"

    # Environment / operating
    rho: float = 1.225
    mu: float = 1.81e-5
    V: float = 20.0  # m/s

    # Geometry (straight wing)
    b: float = 1.2          # FULL span (tip-to-tip)
    c_root: float = 0.18
    taper_ratio: float = 0.6  # c_tip/c_root
    twist_root_deg: float = 0.0
    twist_tip_deg: float = -3.0

    # AoA sweep
    alpha_sweep_deg: Tuple[float, float, float] = (-6.0, 16.0, 1.0)

    # Discretization
    N_panels: int = 80

    # Iteration
    max_iter: int = 250
    tol: float = 1e-5
    relax: float = 0.25

    # Regularization for induced velocity singularities
    core_eps_frac: float = 0.002  # epsilon = core_eps_frac * b

    # Drag sanity
    cd_floor: float = 1e-6        # prevents CL/CD blow-ups and negative-ish issues
    clip_cd_nonnegative: bool = True


CFG = LLTConfig()


# =========================
# Polar interpolation (Re, aoa) with CLAMPING
# =========================

def _linear_interp_1d(x: np.ndarray, y: np.ndarray, xq: float) -> float:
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
        required = {"Re", "aoa_deg", "cl", "cd", "cm"}
        missing = required - set(df_airfoil.columns)
        if missing:
            raise ValueError(f"Polar data missing columns: {missing}")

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
        if len(self._Re_levels) < 2:
            raise ValueError("Need >=2 Reynolds levels to interpolate over Re.")

    def _interp_at_Re(self, Re_level: float, aoa_deg: float) -> Tuple[float, float, float]:
        g = self._groups[Re_level]
        a = g["aoa_deg"].to_numpy(dtype=float)
        cl = g["cl"].to_numpy(dtype=float)
        cd = g["cd"].to_numpy(dtype=float)
        cm = g["cm"].to_numpy(dtype=float)
        return (
            _linear_interp_1d(a, cl, aoa_deg),
            _linear_interp_1d(a, cd, aoa_deg),
            _linear_interp_1d(a, cm, aoa_deg),
        )

    def eval(self, Re_q: float, aoa_q: float) -> Tuple[float, float, float, bool, bool]:
        Re = float(Re_q)
        aoa = float(aoa_q)

        re_clamped = False
        aoa_clamped = False

        if Re < self.re_min:
            Re = self.re_min
            re_clamped = True
        elif Re > self.re_max:
            Re = self.re_max
            re_clamped = True

        if aoa < self.aoa_min:
            aoa = self.aoa_min
            aoa_clamped = True
        elif aoa > self.aoa_max:
            aoa = self.aoa_max
            aoa_clamped = True

        Re_levels = self._Re_levels
        if Re <= Re_levels[0]:
            cl, cd, cm = self._interp_at_Re(float(Re_levels[0]), aoa)
            return cl, cd, cm, re_clamped, aoa_clamped
        if Re >= Re_levels[-1]:
            cl, cd, cm = self._interp_at_Re(float(Re_levels[-1]), aoa)
            return cl, cd, cm, re_clamped, aoa_clamped

        j = np.searchsorted(Re_levels, Re) - 1
        Re0 = float(Re_levels[j])
        Re1 = float(Re_levels[j + 1])
        t = (Re - Re0) / (Re1 - Re0)

        cl0, cd0, cm0 = self._interp_at_Re(Re0, aoa)
        cl1, cd1, cm1 = self._interp_at_Re(Re1, aoa)

        return (
            float(cl0 + t * (cl1 - cl0)),
            float(cd0 + t * (cd1 - cd0)),
            float(cm0 + t * (cm1 - cm0)),
            re_clamped,
            aoa_clamped,
        )


# =========================
# Wing geometry
# =========================

def chord(y: np.ndarray) -> np.ndarray:
    b2 = 0.5 * CFG.b
    c_tip = CFG.c_root * CFG.taper_ratio
    s = np.clip(np.abs(y) / b2, 0.0, 1.0)
    return CFG.c_root + s * (c_tip - CFG.c_root)


def twist_deg(y: np.ndarray) -> np.ndarray:
    b2 = 0.5 * CFG.b
    s = np.clip(np.abs(y) / b2, 0.0, 1.0)
    return CFG.twist_root_deg + s * (CFG.twist_tip_deg - CFG.twist_root_deg)


def wing_area_and_AR() -> Tuple[float, float]:
    c_tip = CFG.c_root * CFG.taper_ratio
    S = CFG.b * 0.5 * (CFG.c_root + c_tip)
    AR = CFG.b**2 / S
    return S, AR


# =========================
# LLT core
# =========================

def make_panels() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    N = CFG.N_panels
    theta = np.linspace(0.0, math.pi, N + 1)
    y_e = 0.5 * CFG.b * np.cos(theta)  # +b/2 .. -b/2
    y_e = np.sort(y_e)                 # -b/2 .. +b/2
    y_c = 0.5 * (y_e[:-1] + y_e[1:])
    dy = (y_e[1:] - y_e[:-1])
    return y_e, y_c, dy


def induced_downwash(y_e: np.ndarray, y_c: np.ndarray, Gamma: np.ndarray) -> np.ndarray:
    """
    Returns w(y) with sign per this influence model.
    We'll make induced drag physical using induced-power form later.
    """
    eps = CFG.core_eps_frac * CFG.b
    w = np.zeros_like(y_c, dtype=float)
    for i, yi in enumerate(y_c):
        s = 0.0
        for j in range(len(Gamma)):
            yL = y_e[j]
            yR = y_e[j + 1]
            dL = yi - yL
            dR = yi - yR
            dL = math.copysign(max(abs(dL), eps), dL)
            dR = math.copysign(max(abs(dR), eps), dR)
            s += Gamma[j] * (1.0 / dL - 1.0 / dR)
        w[i] = s / (4.0 * math.pi)
    return w


def solve_alpha(alpha_deg: float, polar: Polar2D) -> Dict[str, float]:
    y_e, y_c, dy = make_panels()
    c = chord(y_c)
    tw = twist_deg(y_c)

    S, AR = wing_area_and_AR()
    q = 0.5 * CFG.rho * CFG.V**2

    Gamma = np.zeros_like(y_c, dtype=float)
    w = np.zeros_like(y_c, dtype=float)

    clamp_re_flags = np.zeros_like(y_c, dtype=bool)
    clamp_aoa_flags = np.zeros_like(y_c, dtype=bool)

    # Iterate Γ and w
    for _ in range(CFG.max_iter):
        alpha_ind_deg = np.degrees(np.arctan2(w, CFG.V))
        alpha_eff_deg = alpha_deg + tw - alpha_ind_deg
        Re = CFG.rho * CFG.V * c / CFG.mu

        cl = np.zeros_like(y_c)
        cd = np.zeros_like(y_c)

        clamp_re_flags[:] = False
        clamp_aoa_flags[:] = False

        for i in range(len(y_c)):
            cl_i, cd_i, _cm, rcl, acl = polar.eval(float(Re[i]), float(alpha_eff_deg[i]))
            # Drag sanity
            if CFG.clip_cd_nonnegative:
                cd_i = max(0.0, cd_i)
            cd_i = max(CFG.cd_floor, cd_i)

            cl[i] = cl_i
            cd[i] = cd_i
            clamp_re_flags[i] = rcl
            clamp_aoa_flags[i] = acl

        Gamma_new = 0.5 * CFG.V * c * cl
        w_new = induced_downwash(y_e, y_c, Gamma_new)

        err = np.max(np.abs(Gamma_new - Gamma)) / (np.max(np.abs(Gamma_new)) + 1e-12)

        Gamma = (1.0 - CFG.relax) * Gamma + CFG.relax * Gamma_new
        w = (1.0 - CFG.relax) * w + CFG.relax * w_new

        if err < CFG.tol:
            break

    # Final consistent eval (one pass)
    alpha_ind_deg = np.degrees(np.arctan2(w, CFG.V))
    alpha_eff_deg = alpha_deg + tw - alpha_ind_deg
    Re = CFG.rho * CFG.V * c / CFG.mu

    cl = np.zeros_like(y_c)
    cd = np.zeros_like(y_c)
    for i in range(len(y_c)):
        cl_i, cd_i, _cm, rcl, acl = polar.eval(float(Re[i]), float(alpha_eff_deg[i]))
        if CFG.clip_cd_nonnegative:
            cd_i = max(0.0, cd_i)
        cd_i = max(CFG.cd_floor, cd_i)
        cl[i] = cl_i
        cd[i] = cd_i
        clamp_re_flags[i] = rcl
        clamp_aoa_flags[i] = acl

    Gamma = 0.5 * CFG.V * c * cl
    w = induced_downwash(y_e, y_c, Gamma)

    # Section forces
    Lprime = q * c * cl
    Dp_prime = q * c * cd

    # ---- PHYSICAL induced drag via induced power ----
    # Induced power: Pi = rho * ∫ Γ * w dy
    # Depending on sign convention, Γ*w can be negative. Physical Pi >= 0.
    Pi = CFG.rho * float(np.sum(Gamma * w * dy))
    Pi = abs(Pi)  # enforce physical positivity
    Di = Pi / max(CFG.V, 1e-9)

    # Integrate profile drag
    L = float(np.sum(Lprime * dy))
    Dp = float(np.sum(Dp_prime * dy))
    D = Dp + Di

    CL = L / (q * S)
    CDp = Dp / (q * S)
    CDi = Di / (q * S)
    CD = D / (q * S)

    if abs(CL) < 1e-10 or CDi <= 0.0:
        e = 0.0
    else:
        e = CL**2 / (math.pi * AR * CDi)

    return {
        "alpha_deg": float(alpha_deg),
        "CL": float(CL),
        "CDp": float(CDp),
        "CDi": float(CDi),
        "CD": float(CD),
        "e": float(e),
        "clamp_frac_re": float(np.mean(clamp_re_flags)),
        "clamp_frac_aoa": float(np.mean(clamp_aoa_flags)),
        "clamp_frac_any": float(np.mean(np.logical_or(clamp_re_flags, clamp_aoa_flags))),
        "min_cd_used": float(np.min(cd)),
        "max_cd_used": float(np.max(cd)),
        "Pi_W": float(Pi),
    }


def main() -> None:
    polar_path = Path(CFG.polar_parquet)
    if not polar_path.exists():
        raise FileNotFoundError(f"Polar parquet not found: {polar_path.resolve()}")

    df = pd.read_parquet(polar_path)

    if "aoa_deg" not in df.columns:
        for cand in ["aoa (deg)", "aoa", "alpha_deg", "alpha (deg)"]:
            if cand in df.columns:
                df = df.rename(columns={cand: "aoa_deg"})
                break

    required = {"airfoil", "Re", "aoa_deg", "cl", "cd", "cm"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Parquet missing required columns: {missing}")

    airfoils = sorted(df["airfoil"].dropna().unique().tolist())
    if not airfoils:
        raise ValueError("No airfoils found in parquet.")

    a0, a1, da = CFG.alpha_sweep_deg
    alphas = np.arange(a0, a1 + 0.5 * da, da)

    S, AR = wing_area_and_AR()

    rows: List[Dict[str, float | str]] = []
    for a in airfoils:
        df_a = df[df["airfoil"] == a].copy()
        polar = Polar2D(df_a)

        for alpha in alphas:
            sol = solve_alpha(float(alpha), polar)
            rows.append({
                "wing_name": CFG.wing_name,
                "airfoil": a,
                "alpha_deg": sol["alpha_deg"],
                "CL": sol["CL"],
                "CDp": sol["CDp"],
                "CDi": sol["CDi"],
                "CD": sol["CD"],
                "e": sol["e"],
                "Pi_W": sol["Pi_W"],
                "min_cd_used": sol["min_cd_used"],
                "max_cd_used": sol["max_cd_used"],
                "clamp_frac_any": sol["clamp_frac_any"],
                "clamp_frac_re": sol["clamp_frac_re"],
                "clamp_frac_aoa": sol["clamp_frac_aoa"],
                # metadata
                "b_m": CFG.b,
                "S_m2": S,
                "AR": AR,
                "c_root_m": CFG.c_root,
                "taper_ratio": CFG.taper_ratio,
                "twist_root_deg": CFG.twist_root_deg,
                "twist_tip_deg": CFG.twist_tip_deg,
                "V_m_per_s": CFG.V,
                "rho": CFG.rho,
                "mu": CFG.mu,
                "polar_aoa_min_deg": polar.aoa_min,
                "polar_aoa_max_deg": polar.aoa_max,
                "polar_Re_min": polar.re_min,
                "polar_Re_max": polar.re_max,
            })

        print(f"✅ {a}: {len(alphas)} AoA points")

    out = pd.DataFrame(rows).sort_values(["airfoil", "alpha_deg"]).reset_index(drop=True)

    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_csv = out_dir / "llt_all_airfoils.csv"
    out_parq = out_dir / "llt_all_airfoils.parquet"

    out.to_csv(out_csv, index=False)
    out.to_parquet(out_parq, index=False)

    print(f"\n✅ Wrote: {out_csv.resolve()}")
    print(f"✅ Wrote: {out_parq.resolve()}")


if __name__ == "__main__":
    main()