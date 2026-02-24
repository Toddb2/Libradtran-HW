# Comprehensive Guide: Atmospheric Transmission Physics & Simulation (1550 nm)

This document provides a deep dive into the physics of atmospheric transmission and how the Python simulation code (`plot_data3.py`) models these physical phenomena using `libRadtran`.

---

## Part 1: The Physics (The "Why")

### 1. The Fundamental Problem
We want to send a laser beam (photons) from Point A to Point B through the atmosphere. The atmosphere is not empty space; it is a soup of gas molecules ($N_2, O_2, H_2O, CO_2$) and suspended particles (aerosols like dust, soot, salt, water droplets).

As photons travel, they interact with this soup in two ways:
1.  **Absorption:** The photon is swallowed by a molecule/particle and converted to heat. (The photon dies).
2.  **Scattering:** The photon hits a particle and bounces off in a random direction. (The photon is lost from the beam).

### 2. The Beer-Lambert Law
For a horizontal path (constant density), the transmission $T$ is governed by the Beer-Lambert Law:

1004 T(d) = e^{-k_{ext} \cdot d} 1004

*   $d$: Distance traveled (km).
*   $k_{ext}$: The **Extinction Coefficient** (km$^{-1}$). This is the measure of "opacity" per kilometer.

The core task of our simulation is to calculate exactly what $k_{ext}$ is for our specific wavelength (1550 nm) and weather conditions.

### 3. Deconstructing $k_{ext}$ (The Sum of All Fears)
The extinction coefficient is the sum of four distinct physical processes:

1004 k_{ext} = \sigma_{Rayleigh} + \sigma_{Mie} + \kappa_{gas} + \kappa_{aerosol} 1004

#### A. Rayleigh Scattering ($\sigma_{Rayleigh}$) - "The Blue Sky Effect"
*   **What is it?** Scattering of light by air molecules ($N_2, O_2$).
*   **Physics:** Occurs when the particle size is much smaller than the wavelength ($r \ll \lambda$).
*   **Scaling:** It is proportional to $\frac{1}{\lambda^4}$.
*   **At 1550 nm:** Since 1550 nm is a "long" wavelength (infrared), Rayleigh scattering is extremely weak. The wave is too big to "see" the tiny air molecules.
    *   *Impact:* **Negligible (< 1%)**.

#### B. Mie Scattering ($\sigma_{Mie}$) - "The Haze Effect"
*   **What is it?** Scattering by aerosols (dust, water droplets, pollution).
*   **Physics:** Occurs when particle size is roughly equal to the wavelength ($r \approx \lambda$).
*   **At 1550 nm:** Typical atmospheric particles are $0.1 - 10 \mu m$. This overlaps perfectly with our $1.55 \mu m$ laser. The particles act like tiny mirrors, scattering light out of the beam path.
    *   *Impact:* **Dominant (~60-70%)**. This is the main reason transmission isn't 100%.

#### C. Molecular Absorption ($\kappa_{gas}$) - "The Quantum Trap"
*   **What is it?** Gas molecules ($H_2O, CO_2, O_3$) absorbing photons to jump to higher energy states (vibration/rotation).
*   **Physics:** Molecules only absorb specific "colors" (wavelengths) that match their internal energy gaps.
*   **At 1550 nm:** We chose 1550 nm specifically because it sits in a "window" where $H_2O$ and $CO_2$ do *not* have strong absorption lines.
    *   *Impact:* **Low (~20%)**. If we used 1400 nm, this would be nearly 100% (total blockage).

#### D. Aerosol Absorption ($\kappa_{aerosol}$) - "The Dirty Particle"
*   **What is it?** Dark particles (soot, black carbon) absorbing light instead of scattering it.
*   **At 1550 nm:** Depends on how "dirty" the air is. In our model (Rural/Default), it's present but secondary to scattering.
    *   *Impact:* **Moderate (~10-15%)**.

---

## Part 2: The Simulation (The "How")

We use **libRadtran**, a professional radiative transfer library. Specifically, we use the `uvspec` tool.

### 1. The Atmosphere Model (`afglms`)
We don't simulate every single molecule. We use a standard model: **AFGL Mid-Latitude Summer**.
*   It defines a table of Pressure, Temperature, and Gas Concentrations for 50 layers from 0 km to 120 km altitude.
*   *Why Summer?* Summer air holds more water vapor, making it a "worst-case" scenario compared to winter.

### 2. The Solver (`mystic`)
We use `mystic`, a Monte Carlo solver.
*   Instead of solving complex calculus equations, it shoots 100,000 virtual photons into the atmosphere and tracks them.
*   It counts how many survive and how many are scattered/absorbed.

---

## Part 3: The Code Walkthrough (`plot_data3.py`)z
Here is how the Python script orchestrates this physics experiment.

### Step 1: The "Lab Setup" (Configuration String)
Lines 30-45 define the input file for `uvspec`.
```python
atmosphere_file ./data/atmmod/afglms.dat  # Load the standard atmosphere
aerosol_default                           # Add standard rural haze
wavelength 1550.0 1550.0                  # Set the laser color
verbose                                   # CRITICAL: Tells uvspec to print the math
```

### Step 2: Running the Experiment
Lines 49-60 use `subprocess.run`.
*   This is like typing the command in the terminal, but Python does it for you.
*   It captures the `stderr` (standard error) output, because that's where `uvspec` prints the verbose data tables.

### Step 3: Data Mining (Parsing)
This is the most complex part of the script (Lines 68-130).
The `uvspec` output contains a table called `*** optical_properties()`. It looks like this:

| Layer | Altitude | Rayleigh | Aerosol Scat | Aerosol Abs | Mol Abs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 48 | 0.0000 | 1.6e-04 | 0.0260 | 0.0053 | 0.0074 |

**The Logic:**
1.  **Find the Table:** `blocks = verbose_output.split("*** optical_properties()")`
2.  **Find Ground Level:** Loop through lines until we find `0.0000` in the altitude column.
3.  **Extract `dtau`:** `dtau` stands for **Delta Optical Depth**. It is a unitless measure of how much light is lost in that specific layer.
    *   $dtau_{total} = dtau_{Rayleigh} + dtau_{Aerosol} + dtau_{Gas}$
4.  **Calculate $k_{ext}$:**
    1004 k_{ext} = \frac{dtau_{total}}{\text{Layer Thickness (1 km)}} 1004

### Step 4: The Prediction (Plotting)
Lines 133-150 apply the Beer-Lambert Law.
```python
transmittances = np.exp(-extinction_coefficient_per_km * distances_km)
```
*   It takes the $k_{ext}$ we "measured" from the simulation (approx 0.036).
*   It calculates the transmission for every distance from 0 to 20 km.
*   It plots the result.

### Summary
1.  **Physics:** 1550 nm is great because gas doesn't absorb it, but dust (aerosols) still scatters it.
2.  **Simulation:** `uvspec` calculates the scattering/absorption for a standard atmosphere.
3.  **Code:** Python runs `uvspec`, reads the "opacity" ($k_{ext}$) at sea level, and draws the exponential decay curve.

---

## Part 4: Case Study - Scottish Weather Analysis

To understand real-world performance, we simulated three specific scenarios relevant to Scottish environments.

### 1. The Scenarios
*   **Baseline (Clear Summer):** The standard reference. Mid-Latitude Summer atmosphere, Rural aerosols, 23 km visibility.
*   **Scottish (Clear Winter):** Mid-Latitude Winter atmosphere (drier air), Rural aerosols, 20 km visibility.
*   **Scottish (Mist/Drizzle):** Mid-Latitude Winter atmosphere, Rural aerosols, reduced visibility (4 km) to simulate light mist.

### 2. Simulation Results (Extinction Coefficients)

| Scenario | $k_{ext}$ (km$^{-1}$) | Transmission @ 10km | Dominant Factor |
| :--- | :--- | :--- | :--- |
| **Baseline** | **0.0360** | ~70% | Aerosol Scattering (Background) |
| **Scottish Clear** | **0.0398** | ~67% | Aerosol Scattering (Slightly higher) |
| **Scottish Mist** | **0.2368** | **~9%** | **Strong Mie Scattering** |

### 3. Physics Interpretation
*   **Winter vs. Summer:** Interestingly, the "Clear Winter" scenario has slightly *higher* extinction than Summer (0.040 vs 0.036). While winter air holds less water vapor (reducing molecular absorption), the slight reduction in visibility (23km $\to$ 20km) increases aerosol scattering enough to offset the gain.
*   **The "Mist" Wall:** The jump to **0.237 km$^{-1}$** in the Mist scenario is dramatic. This confirms that **Mie Scattering** is the primary enemy of Free Space Optical (FSO) links.
    *   At 1550 nm, water droplets in mist act as perfect scattering centers.
    *   While the link works well at 10km in clear weather (67-70% signal), it is effectively blocked in mist (only 9% signal remains).

### 4. Conclusion
1550 nm is an excellent choice for avoiding atmospheric gas absorption ($CO_2, H_2O$). However, it cannot bypass the laws of geometric optics: if the physical path is blocked by particles (mist/fog) comparable in size to the wavelength, the signal will be scattered. High-reliability links in Scotland would require backup RF links or shorter hop distances to survive mist events.
