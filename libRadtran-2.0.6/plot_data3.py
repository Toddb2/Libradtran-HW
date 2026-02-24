import pathlib
import subprocess
import re
import numpy as np
import matplotlib.pyplot as plt
import sys

# --- Configuration ---
libradtran_version = '2.0.6'
laser_wavelength_nm = 1550.0
max_distance_km = 70.0
num_distance_points = 200
MC_PHOTONS = 100000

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

# --- uvspec Input String ---
input_file_str = f'''
data_files_path ./data
atmosphere_file ./data/atmmod/afglms.dat
aerosol_default
aerosol_visibility 23
aerosol_haze 1
aerosol_season 1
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

# --- Run uvspec ---
print(f"Running uvspec (MYSTIC) for {laser_wavelength_nm} nm...")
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
        print("Error: uvspec produced no verbose output.")
        sys.exit()

    # Save verbose output to file
    verbose_output_file = libradtran_path / 'uvspec_verbose_output.txt'
    with open(verbose_output_file, 'w') as f:
        f.write(verbose_output)
    print(f"Saved verbose output to {verbose_output_file}")

except Exception as e:
    print(f"Error running uvspec: {e}")
    sys.exit()

# --- Parse Verbose Output ---
print("Parsing verbose output...")
extinction_coefficient_per_km = None

try:
    # Split output into blocks by "*** optical_properties()"
    blocks = verbose_output.split("*** optical_properties()")
    k_ext_values = []

    for block in blocks[1:]: # Skip the first part before any table
        # Find the data table. It starts after the header lines and a dashed line.
        # We look for the dashed line separator.
        lines = block.split('\n')
        data_start_idx = -1
        for i, line in enumerate(lines):
            if line.strip().startswith('---') and 'lc |' not in line: # Found the separator line
                data_start_idx = i + 1
                break
        
        if data_start_idx == -1:
            continue

        # Parse data lines
        layers = []
        for line in lines[data_start_idx:]:
            line = line.strip()
            if line.startswith('sum |'):
                break
            if not line:
                continue
            
            # Regex to match data lines: "48 |   0.0000 | ..."
            match = re.match(r"^\s*(\d+)\s*\|\s*([\d\.]+)\s*\|(.*)", line)
            if match:
                layer_idx = int(match.group(1))
                z_km = float(match.group(2))
                rest = match.group(3)
                # Extract all floating point numbers from the rest of the line
                values = [float(x) for x in re.findall(r"[-+]?\d*\.\d+(?:[eE][-+]?\d+)?", rest)]
                layers.append({'z': z_km, 'values': values})

        # Find z=0 layer
        z0_layer = next((l for l in layers if l['z'] == 0.0), None)
        if z0_layer:
            # Find the layer above to calculate thickness
            # Assuming layers are ordered by altitude descending or we can find the next one up
            # In the output, index 48 is 0.0, index 47 is 1.0.
            # So we look for the layer with the next higher altitude
            
            # Sort layers by z just in case
            layers.sort(key=lambda x: x['z'])
            
            # z0_layer is at index 0 after sort
            if len(layers) > 1:
                z1_layer = layers[1]
                thickness = z1_layer['z'] - z0_layer['z']
                
                vals = z0_layer['values']
                # Columns based on the header:
                # 0: Rayleigh dtau
                # 1: Aer scat
                # 2: Aer abs
                # 3: Aer asy
                # 4: WC scat
                # 5: WC abs
                # 6: WC asy
                # 7: IC scat
                # 8: IC abs
                # 9: IC asy
                # 10: ff
                # 11: g1
                # 12: g2
                # 13: f
                # 14: Mol abs
                
                if len(vals) >= 15:
                    dtau_ray = vals[0]
                    dtau_aer_scat = vals[1]
                    dtau_aer_abs = vals[2]
                    dtau_wc_scat = vals[4]
                    dtau_wc_abs = vals[5]
                    dtau_ic_scat = vals[7]
                    dtau_ic_abs = vals[8]
                    dtau_mol_abs = vals[14]
                    
                    total_dtau = (dtau_ray + dtau_aer_scat + dtau_aer_abs + 
                                  dtau_wc_scat + dtau_wc_abs + 
                                  dtau_ic_scat + dtau_ic_abs + dtau_mol_abs)
                    
                    k_ext = total_dtau / thickness
                    k_ext_values.append(k_ext)
                    print(f"  Found k_ext = {k_ext:.6f} km^-1 (thickness {thickness} km)")

    if k_ext_values:
        extinction_coefficient_per_km = np.mean(k_ext_values)
        print(f"Average k_ext: {extinction_coefficient_per_km:.6f} km^-1")
    else:
        print("Could not find extinction coefficient.")
        sys.exit()

except Exception as e:
    print(f"Parsing error: {e}")
    sys.exit()

# --- Plotting ---
distances_km = np.linspace(0.0, max_distance_km, num_distance_points)
transmittances = np.exp(-extinction_coefficient_per_km * distances_km)

print(f"Transmittance at {max_distance_km} km: {transmittances[-1]:.4f}")

try:
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(distances_km, transmittances, 'b-', label=f'{laser_wavelength_nm} nm')
    ax.set_xlabel('Distance (km)')
    ax.set_ylabel('Transmittance')
    ax.set_title(f'Horizontal Transmission at {laser_wavelength_nm} nm\nk_ext = {extinction_coefficient_per_km:.4f} /km')
    ax.grid(True)
    ax.legend()
    
    output_file = libradtran_path / f'Horizontal_Transmission_{int(laser_wavelength_nm)}nm.png'
    fig.savefig(output_file, dpi=300)
    print(f"Saved plot to {output_file}")

    # Save data to CSV
    csv_file = libradtran_path / 'transmission_data.csv'
    data = np.column_stack((distances_km, transmittances))
    np.savetxt(csv_file, data, delimiter=',', header='Distance_km,Transmittance', comments='')
    print(f"Saved transmission data to {csv_file}")
    
except Exception as e:
    print(f"Plotting error: {e}")
