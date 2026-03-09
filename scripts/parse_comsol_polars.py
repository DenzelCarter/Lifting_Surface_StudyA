#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import List

import pandas as pd

NUM_TOKEN_RE = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eEdD][-+]?\d+)?")

SCHEMA = [
    "Re",
    "aoa_deg",
    "Lprime_N_per_m",
    "Dprime_N_per_m",
    "Mprime_N",
    "cl",
    "cd",
    "cm",
    "cl_over_cd",
    "max_wall_resolution",
]


def _split_tokens(line: str) -> List[str]:
    s = line.strip().replace(";", " ").replace(",", " ")
    return [t for t in s.split() if t]


def _numeric_token_count(line: str) -> int:
    return len(NUM_TOKEN_RE.findall(line))


def _looks_numeric_row(line: str, min_tokens: int = 2) -> bool:
    s = line.strip()
    if not s:
        return False
    toks = _split_tokens(s)
    if not toks:
        return False
    # starts with a numeric token and has enough numeric tokens overall
    return (NUM_TOKEN_RE.fullmatch(toks[0]) is not None) and (_numeric_token_count(s) >= min_tokens)


def _find_first_numeric_row(lines: List[str]) -> int:
    for i, line in enumerate(lines):
        if _looks_numeric_row(line, min_tokens=2):
            return i
    raise ValueError("No numeric data rows found.")


def _read_numeric_block(lines: List[str], start_idx: int) -> pd.DataFrame:
    rows: List[List[str]] = []
    started = False

    for line in lines[start_idx:]:
        toks = _split_tokens(line)
        if not toks:
            if started:
                break
            continue

        if _looks_numeric_row(line, min_tokens=2):
            started = True
            rows.append(toks)
        else:
            if started:
                break

    if not rows:
        raise ValueError("Parsed zero numeric rows.")

    ncols = max(len(r) for r in rows)
    padded = [r + [None] * (ncols - len(r)) for r in rows]
    df = pd.DataFrame(padded)

    # Convert to floats; handle COMSOL's D exponent
    for c in df.columns:
        df[c] = (
            df[c]
            .astype(str)
            .str.replace("D", "E")
            .str.replace("d", "e")
        )
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df = df.dropna(axis=1, how="all")
    return df


def parse_one_file(path: Path) -> pd.DataFrame:
    airfoil = path.stem
    lines = path.read_text(errors="ignore").splitlines()

    first = _find_first_numeric_row(lines)
    df = _read_numeric_block(lines, first)

    # Robust Detection of Missing Reynolds Number
    # Heuristic: If the first column's maximum absolute value is small (e.g., < 1000),
    # and typical Reynolds numbers are > 10,000, then the first column is likely AoA.
    first_col_max = df.iloc[:, 0].abs().max()
    if first_col_max < 1000:
        # Check if the file name already implies a Reynolds number (optional, but good for logs)
        print(f"  - {path.name}: First column values are small (max={first_col_max}). Assuming missing Re.")
        df.insert(0, "Re", 300000.0)

    if df.shape[1] < len(SCHEMA):
        # Pad with NaNs if we're still short on columns, rather than failing immediately
        for i in range(len(SCHEMA) - df.shape[1]):
            df[f"extra_{i}"] = np.nan
        print(f"  - {path.name}: Warning: Still short on columns. Padded with NaNs.")

    # Only take the columns we need
    df = df.iloc[:, : len(SCHEMA)].copy()
    df.columns = SCHEMA

    # Flip sign of pitching moment and moment coefficient to match standard convention
    # (Standard: nose-up positive, nose-down negative)
    df["Mprime_N"] = -df["Mprime_N"]
    df["cm"] = -df["cm"]

    # Drop rows that are entirely NaN across schema (just in case)
    df = df.dropna(subset=SCHEMA, how="all")

    # Add identifiers
    df.insert(0, "airfoil", airfoil)
    df.insert(1, "source_file", path.as_posix())

    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--polars_dir", type=str, default="data/raw/polars", help="Folder containing *.txt polar exports.")
    ap.add_argument("--out_dir", type=str, default="data/processed", help="Output folder.")
    ap.add_argument("--out_stem", type=str, default="comsol_polars", help="Base name for outputs.")
    ap.add_argument("--write_csv", action="store_true", help="Also write CSV.")
    args = ap.parse_args()

    polars_dir = Path(args.polars_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(polars_dir.glob("*.txt"))
    if not files:
        raise SystemExit(f"No .txt files found in: {polars_dir.resolve()}")

    dfs = []
    errors = []
    for f in files:
        try:
            dfs.append(parse_one_file(f))
        except Exception as e:
            errors.append((f.name, str(e)))

    if not dfs:
        raise SystemExit(f"Parsed 0 files successfully. Errors: {errors}")

    out = pd.concat(dfs, ignore_index=True)

    parquet_path = out_dir / f"{args.out_stem}.parquet"
    out.to_parquet(parquet_path, index=False)

    if args.write_csv:
        csv_path = out_dir / f"{args.out_stem}.csv"
        out.to_csv(csv_path, index=False)

    print(f"✅ Parsed {len(dfs)}/{len(files)} files -> {parquet_path}")
    if args.write_csv:
        print(f"✅ Also wrote CSV -> {csv_path}")

    if errors:
        print("\n⚠️ Some files failed to parse:")
        for name, msg in errors:
            print(f"  - {name}: {msg}")


if __name__ == "__main__":
    main()