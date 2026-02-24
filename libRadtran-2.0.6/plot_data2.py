import pathlib
import subprocess
import matplotlib.pyplot as plt
import sys
import numpy as np
import time

start_time = time.perf_counter()

libradtran_version = '2.0.6'
libradtran_path = pathlib.Path.cwd()
data_path = libradtran_path / 'data'
uvspec_path = libradtran_path / 'bin' / 'uvspec'
MC_PHOTONS = 100000000 # Number of photons increase for less noise

#uvspec Input 
input_file_str = f'''
data_files_path {data_path}
atmosphere_file {data_path}/atmmod/afglms.dat
source solar {data_path}/solar_flux/kurudz_1.0nm.dat

wavelength 600 2000 #no data below 600nm and dont care about above 2000nm 

sza 30.0

aerosol_default
aerosol_visibility 23

albedo 0.1

# --- Use MYSTIC solver ---
rte_solver mystic
mc_photons {MC_PHOTONS}
# ---

# We want the direct beam transmittance
output_quantity transmittance
output_user lambda edir
quiet
'''
print("Script running")
#Run uvspec and Capture Standard Output
try:
    process_result = subprocess.run(
        [str(uvspec_path)],
        input=input_file_str,
        capture_output=True,
        text=True,
        check=True, 
        cwd=libradtran_path
    )
    spectrum_output = process_result.stdout

except subprocess.CalledProcessError as e:
    print(f"Error running uvspec (exit code {e.returncode}). Check stderr for details:")
    print(e.stderr)
    sys.exit()
except Exception as e:
    print(f"An unexpected error occurred running uvspec: {e}")
    sys.exit()

print("Parsing spectrum output...")
wavelengths = []
transmittance = []

# output is lambda edir (edir is transmittance)
for line in spectrum_output.strip().split('\n'):
    if not line.strip() or line.strip().startswith('#'):
        continue
    try:
        parts = line.split()
        if len(parts) >= 2:
            wavelengths.append(float(parts[0]))
            transmittance.append(float(parts[1]))
    except ValueError as e:
        print(f"Skipping line due to parsing error: '{line.strip()}' - {e}")
        continue

if not wavelengths:
    print("Error: No spectral data parsed. Check uvspec output format.")
    sys.exit()

print("Plotting wavelength spectrum (MYSTIC)...")
try:
    fig, ax = plt.subplots(figsize=(12, 7))
    
    ax.plot(wavelengths, transmittance, color='black', linewidth=1.0, label=f'Direct Transmittance (SZA 30, MYSTIC N={MC_PHOTONS})')
    ax.set_xlabel('Wavelength (nm)', fontsize=12)
    ax.set_ylabel('Direct Atmospheric Transmittance', fontsize=12)
    ax.set_title('Atmospheric Transmission Spectrum (MYSTIC)', fontsize=14)
    ax.grid(True, linestyle='--', alpha=0.7)
    ax.set_ylim(0, 1.05)
    
    # Use the min/max from the data, but handle empty list just in case
    if wavelengths:
        ax.set_xlim(np.min(wavelengths), np.max(wavelengths))
    else:
        ax.set_xlim(400, 2000)


    # Highlight key FSO windows
    ax.axvspan(1530, 1565, color='green', alpha=0.2, label='1550 nm Window')

    ax.legend(loc='lower left')
    ax.tick_params(labelsize=10)

    output_png_file = 'Wavelength_Spectrum_MYSTIC.png'
    fig.savefig(output_png_file, dpi=300, bbox_inches='tight')
    print(f"Plot saved as {output_png_file}")
    plt.show()

except Exception as e:
    print(f"Error occurred during plotting: {e}")
    print("Make sure matplotlib and numpy are installed (`pip install matplotlib numpy`).")

print("Script completed.")

end_time = time.perf_counter()

elapsed_time = end_time - start_time
print(f"Elapsed time: {elapsed_time:.2f} seconds")