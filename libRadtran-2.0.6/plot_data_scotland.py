import pathlib
import subprocess
import re
import numpy as np
import matplotlib.pyplot as plt
import sys

# --- Configuration ---
libradtran_version = '2.0.6'
laser_wavelength_nm = 1550.0
max_distance_km = 20.0
num_distance_points = 200
MC_PHOTONS = 100000

# --- Scenarios ---
scenarios = [
    {
        "name": "Baseline (Clear Summer)",
        "atm": "afglms.dat",
        "aerosol_haze": 1, # Rural
        "aerosol_season": 2, # Summer
        "vis": 23,
        "color": "blue"
    },
    {
        "name": "Scottish (Clear Winter)",
        "atm": "afglmw.dat",
        "aerosol_haze": 1, # Rural
        "aerosol_season": 1, # Winter
        "vis": 20,
        "color": "green"
    },
    {
        "name": "Scottish (Mist/Drizzle)",
        "atm": "afglmw.dat",
        "aerosol_haze": 1, # Rural
        "aerosol_season": 1, # Winter
        "vis": 4,
        "color": "red"
    }
]

# --- Paths ---
try:
    script_dir = pathlib.Path(__file__).parent.resolve()
except NameError:
    script_dir = pathlib.Path.cwd()

libradtran_path = script_dir
base_path = script_dir.parent

if not (libradtran_path / 'bin' / 'uvspec').is_file():
    print(f"Error: uvspec not found at {libradtran_path / 'bin' / 'uvspec'}")
    sys.exit()

uvspec_path = libradtran_path / 'bin' / 'uvspec'

# --- Function to Run Simulation ---
def run_simulation(weather):
    print(f"Running simulation for: {weather['name']}...")
    
    input_file_str = f'''
data_files_path ./data
atmosphere_file ./data/atmmod/{weather['atm']}
aerosol_default
aerosol_visibility {weather['vis']}
aerosol_haze {weather['aerosol_haze']}
aerosol_season {weather['aerosol_season']}
aerosol_vulcan 1
albedo 0.1
sza 0
source solar ./data/solar_flux/kurudz_1.0nm.dat
wavelength {laser_wavelength_nm} {laser_wavelength_nm}
rte_solver mystic
mc_photons {MC_PHOTONS}
zout 0
verbose
'''

    try:
        process_result = subprocess.run(
            [str(uvspec_path)],
            input=input_file_str,
            capture_output=True,
            text=True,
            check=False,
            cwd=libradtran_path
        )
        verbose_output = process_result.stderr
        
        if not verbose_output:
            print(f"Error: uvspec produced no verbose output for {weather['name']}.")
            return None

        return verbose_output

    except Exception as e:
        print(f"Error running uvspec: {e}")
        return None

# --- Function to Parse Output ---
def parse_k_ext(verbose_output, weather):
    try:
        blocks = verbose_output.split("*** optical_properties()")
        k_ext_values = []

        for block in blocks[1:]:
            lines = block.split('\n')
            data_start_idx = -1
            for i, line in enumerate(lines):
                if line.strip().startswith('---') and 'lc |' not in line:
                    data_start_idx = i + 1
                    break
            
            if data_start_idx == -1:
                continue

            layers = []
            for line in lines[data_start_idx:]:
                line = line.strip()
                if line.startswith('sum |'):
                    break
                if not line:
                    continue
                
                match = re.match(r"^\s*(\d+)\s*\|\s*([\d\.]+)\s*\|(.*)", line)
                if match:
                    z_km = float(match.group(2))
                    rest = match.group(3)
                    values = [float(x) for x in re.findall(r"[-+]?\d*\.\d+(?:[eE][-+]?\d+)?", rest)]
                    layers.append({'z': z_km, 'values': values})

            z0_layer = next((l for l in layers if l['z'] == 0.0), None)
            if z0_layer:
                layers.sort(key=lambda x: x['z'])
                if len(layers) > 1:
                    z1_layer = layers[1]
                    thickness = z1_layer['z'] - z0_layer['z']
                    vals = z0_layer['values']
                    
                    if len(vals) >= 15:
                        # Summing all dtau components
                        dtau_ray = vals[0]
                        dtau_aer_scat = vals[1]
                        dtau_aer_abs = vals[2]
                        dtau_mol_abs = vals[14]
                        
                        # print(f"    Debug {scenario['name']}: Ray={dtau_ray:.6f}, AerScat={dtau_aer_scat:.6f}, AerAbs={dtau_aer_abs:.6f}, MolAbs={dtau_mol_abs:.6f}")

                        total_dtau = vals[0] + vals[1] + vals[2] + vals[4] + vals[5] + vals[7] + vals[8] + vals[14]
                        k_ext = total_dtau / thickness
                        k_ext_values.append(k_ext)

        if k_ext_values:
            return np.mean(k_ext_values)
        else:
            return None

    except Exception as e:
        print(f"Parsing error: {e}")
        return None

# --- Main Loop ---
results = []

for sc in scenarios:
    output = run_simulation(sc)
    if output:
        k_ext = parse_k_ext(output, sc)
        if k_ext:
            print(f"  -> Extinction Coefficient: {k_ext:.4f} /km")
            results.append({
                "scenario": sc,
                "k_ext": k_ext
            })
        else:
            print("  -> Failed to parse k_ext")
    else:
        print("  -> Simulation failed")

# --- Plotting ---
print("Generating plot...")
distances_km = np.linspace(0.0, max_distance_km, num_distance_points)

try:
    fig, ax = plt.subplots(figsize=(10, 6))
    
    csv_data = [distances_km]
    csv_header = "Distance_km"

    for res in results:
        sc = res["scenario"]
        k_ext = res["k_ext"]
        transmittances = np.exp(-k_ext * distances_km)
        
        label = f"{sc['name']} (k={k_ext:.3f}/km)"
        ax.plot(distances_km, transmittances, color=sc['color'], linewidth=2, label=label)
        
        csv_data.append(transmittances)
        csv_header += f",{sc['name'].replace(' ', '_')}"

    ax.set_xlabel('Distance (km)')
    ax.set_ylabel('Transmittance')
    ax.set_title(f'Atmospheric Transmission Comparison (1550 nm)\nImpact of Scottish Weather Conditions')
    ax.grid(True, which='both', linestyle='--', alpha=0.7)
    ax.legend()
    
    output_file = libradtran_path / 'Scottish_Transmission_Comparison.png'
    fig.savefig(output_file, dpi=300)
    print(f"Saved plot to {output_file}")

    # Save CSV
    csv_file = libradtran_path / 'scottish_transmission_data.csv'
    data_matrix = np.column_stack(csv_data)
    np.savetxt(csv_file, data_matrix, delimiter=',', header=csv_header, comments='')
    print(f"Saved data to {csv_file}")

except Exception as e:
    print(f"Plotting error: {e}")
