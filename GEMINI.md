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
   python scripts/plotting/plot_spanwise_bemt.py  # New: Detailed spanwise distributions
   ```

## CFD Integration (OpenFOAM)
We are transitioning from COMSOL to OpenFOAM for high-fidelity 2D polar generation and future 3D rotor analysis.

### Environment & Workflow
- **Software:** OpenFOAM-2412 installed on WSL Ubuntu.
- **Paths:** WSL uses a symbolic link `~/cfd_runs` pointing to the project's `cfd_runs/` folder on the Windows drive.
- **Post-Processing:** Use `touch case.foam` inside run directories to view results in ParaView (Windows).
- **Force Extraction:** `forceCoeffs` function object is configured in `system/controlDict` to output $C_l$ and $C_d$.

### Progress Summary (March 6, 2026)
1. **Tutorial:** Successfully ran `airFoil2D` tutorial ($\alpha \approx 8^\circ$, $Re \approx 1.7M$). Plotted convergence in `results/plots/tutorial_convergence.pdf`.
2. **NACA 0018 Script:** Created `scripts/generate_naca0018.py` to generate airfoil STLs.
3. **Meshing Strategy:** 
   - Initial 2D `snappyHexMesh` attempts failed due to 3D cell skewness and floating point exceptions.
   - **Current Stable Setup:** `cfd_runs/naca0018_2d/` uses a perfectly flat 2D background mesh (`blockMesh`) with robust `snappyHexMesh` snapping and conservative relaxation factors in `fvSolution`.
4. **Current Status:** The robust 2D case is configured and ready for its first full run.

### Next Steps
- **Validation Run:** Execute the robust 2D NACA 0018 simulation at 0° AoA to verify stability and $C_d$.
- **Polar Automation:** Develop a Python loop to update `0/U` boundary conditions for a sweep of AoA (-5° to 20°) and Reynolds numbers.
- **3D Implementation:** Transition the meshing workflow to `snappyHexMesh` for full 3D rotor geometries defined in `assets/models_3d/`.

## Development Conventions
- **Data Integrity:** `data/raw/thrust_stand/rotor_log.csv` is the central registry for all tested Lifting Surfaces (LS). All experimental data must be linked to an `ls_id` defined in this file.
- **Modular Solvers:** The `BEMTSolver` class in `scripts/aero_models/bemt.py` should be used for all BEMT calculations to ensure consistency in geometry and interpolation logic.
- **Visualization:** Plotting scripts are configured to output `.pdf` files to `results/plots/` subfolders without interactive pop-ups, suitable for automated reporting.
- **Naming Convention:** Experimental files follow `LS_XX_YY.csv` where `XX` is the Lifting Surface ID and `YY` is the test number.
