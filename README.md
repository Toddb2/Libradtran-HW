# LibRadtran Project Environment

This repository contains the `libRadtran-2.0.6` source code and custom Python analysis scripts.

## Environment Setup

To recreate the Python environment:

1.  **Clone the repository:**
    ```bash
    git clone <your-repo-url>
    cd LibRadtran
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **LibRadtran Binaries:**
    The compiled binaries in `libRadtran-2.0.6/bin/` are **excluded** from this repository because they are system-specific.
    *   **On a new Linux/Mac/WSL machine:** You must recompile `libRadtran`.
        ```bash
        cd libRadtran-2.0.6
        ./configure
        make
        ```
    *   **On Windows:** Use WSL (Windows Subsystem for Linux) to compile and run `libRadtran`.

## Usage

The main Python scripts are in the `libRadtran-2.0.6` directory:
*   `Plot_data.py`
*   `plot_data_scotland.py`

Run them using:
```bash
python libRadtran-2.0.6/plot_data_scotland.py
```
