import pandas as pd
import matplotlib.pyplot as plt
import os

# Path to the data file
data_path = 'cfd_runs/airFoil2D/postProcessing/forceCoeffs1/0/coefficient.dat'

# Read the file, skipping the header lines
# The OpenFOAM coefficient.dat file has a specific header format.
with open(data_path, 'r') as f:
    lines = f.readlines()

# Find the start of the actual data
data_start = 0
for i, line in enumerate(lines):
    if not line.startswith('#'):
        data_start = i
        break

# Extract the data columns
# Column mapping (standard OpenFOAM):
# 0: Time, 1: Cd, 2: Cs, 3: Cl, 4: CmRoll, 5: CmPitch, 6: CmYaw, ...
data = []
for line in lines[data_start:]:
    parts = line.split()
    if len(parts) >= 4:
        data.append([float(parts[0]), float(parts[1]), float(parts[3])])

df = pd.DataFrame(data, columns=['Iteration', 'Cd', 'Cl'])

# Plotting
fig, ax1 = plt.subplots(figsize=(10, 6))

ax1.set_xlabel('Iteration')
ax1.set_ylabel('Lift Coefficient (Cl)', color='tab:blue')
ax1.plot(df['Iteration'], df['Cl'], color='tab:blue', label='Cl')
ax1.tick_params(axis='y', labelcolor='tab:blue')

ax2 = ax1.twinx()
ax2.set_ylabel('Drag Coefficient (Cd)', color='tab:red')
ax2.plot(df['Iteration'], df['Cd'], color='tab:red', label='Cd')
ax2.tick_params(axis='y', labelcolor='tab:red')

plt.title('Airfoil2D Tutorial Convergence: Cl and Cd vs. Iterations')
fig.tight_layout()
plt.savefig('results/plots/tutorial_convergence.pdf')
print("Plot saved to results/plots/tutorial_convergence.pdf")
