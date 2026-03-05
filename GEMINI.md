# Lifting Surface Design Project

## Project Overview
This project is an aerodynamic analysis and experimental validation suite for lifting surfaces, specifically rotor blades. It implements aerodynamic models such as Blade Element Momentum Theory (BEMT) and Lifting Line Theory (LLT) to predict rotor performance (thrust, power, efficiency) based on 2D airfoil polars. These predictions are then compared against experimental data obtained from a Tyto 1585 thrust stand.

### Prompting Guidelines
At each step where my intervention is required, give me a concise update of what you did and why before I move on to the next step.

### Core Technologies
- **Language:** Python 3
- **Libraries:** NumPy, Pandas, SciPy, Matplotlib
- **Data Formats:** CSV (raw data, rotor logs), Parquet (processed summaries and polars)

### Architecture
- `scripts/aero_models/`: Contains the core aerodynamic solvers.
    - `bemt.py`: High-fidelity Local BEMT solver with Reynolds-varying polar interpolation and Prandtl Tip/Root Loss factors.
    - `llt.py`: Lifting Line Theory implementation.
- `scripts/plotting/`: Scripts for generating PDF plots of results and comparisons.
- `scripts/`: Data processing and comparison scripts.
    - `parse_comsol_polars.py`: Processes CFD-generated polar data.
    - `parse_thrust_stand.py`: Processes experimental CSVs using `rotor_log.csv` for metadata.
    - `compare_bemt_thrust.py`: Runs BEMT simulations and calculates experimental Figure of Merit (FM) for validation.
- `data/`:
    - `raw/thrust_stand/`: Contains `rotor_log.csv` (the source of truth for rotor geometry) and experimental CSV files (naming convention: `LS_XX_YY.csv`).
    - `raw/polars/`: Raw airfoil polar data.
    - `processed/`: Standardized Parquet files for faster loading.

## Building and Running

### Prerequisites
Install dependencies via pip:
```bash
pip install -r requirements.txt
```

### Key Commands
1. **Process Polar Data:**
   ```bash
   python scripts/parse_comsol_polars.py
   ```
2. **Process Experimental Data:**
   ```bash
   python scripts/parse_thrust_stand.py
   ```
3. **Run BEMT vs. Experiment Comparison:**
   ```bash
   python scripts/compare_bemt_thrust.py
   ```
4. **Generate Plots:**
   ```bash
   python scripts/plotting/plot_comparison.py
   python scripts/plotting/plot_bemt_results.py
   python scripts/plotting/plot_polars.py
   ```

## Development Conventions
- **Data Integrity:** `data/raw/thrust_stand/rotor_log.csv` is the central registry for all tested Lifting Surfaces (LS). All experimental data must be linked to an `ls_id` defined in this file.
- **Modular Solvers:** The `BEMTSolver` class in `scripts/aero_models/bemt.py` should be used for all BEMT calculations to ensure consistency in geometry and interpolation logic.
- **Visualization:** Plotting scripts are configured to output `.pdf` files to `results/plots/` subfolders without interactive pop-ups, suitable for automated reporting.
- **Naming Convention:** Experimental files follow `LS_XX_YY.csv` where `XX` is the Lifting Surface ID and `YY` is the test number.
