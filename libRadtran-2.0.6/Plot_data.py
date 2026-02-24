import pathlib
import subprocess

import matplotlib.pyplot as plt

libradtran_version = '2.0.6'
libradtran_path = pathlib.Path(
    pathlib.Path.cwd(),
    f'libRadtran-{libradtran_version}',
)
uvspec_path = pathlib.Path(
    libradtran_path,
    'bin',
    'uvspec'
)

# change input parameters here as normal
# comments also work so just put # before any line as normal
input_file = f'''
data_files_path {libradtran_path}/data
wavelength 300 1550
source solar
sza 0

aerosol_default
aerosol_visibility 6
aerosol_haze 1
aerosol_season 1
aerosol_vulcan 1

# if you want to change atmosphere_file just change the afglms part but
# keep the path and .dat unless you use a file located somewhere else
atmosphere_file {libradtran_path}/data/atmmod/afglms.dat

albedo 0.3

rte_solver disort 
number_of_streams 8

# output_user lambda edir
output_quantity reflectivity
'''

output_file = subprocess.run(
    [str(uvspec_path)],
    input=input_file,
    stdout=subprocess.PIPE,
    text=True,
    check=True
).stdout

wavelengths = []
edirs = []
lines = output_file.splitlines()
for line in lines:
    # *_ is used to catch any extra output in case you don't put output_user lambda edir
    # if you want any extra output just add variables before *_ e.g wavelength, edir, edn, eup, *_
    wavelength, edir, *_ = map(float, line.split())
    wavelengths.append(wavelength)
    edirs.append(edir)

fig, ax = plt.subplots()
fig.set_size_inches(12,5)
ax.plot(wavelengths, edirs)
ax.set_xlabel(xlabel='Wavelength (nm)')
ax.set_ylabel(ylabel='Transmission')
ax.grid(visible=True)
fig.savefig('Transmission.png')  # Save the plot as a .png file
plt.show()  # Display the plot in a figure
