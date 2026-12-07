# Iterative MM/MD (Amber) ↔ QM (Gaussian) Structure Preparation & Back-Mapping Pipeline

A modular, human-in-the-loop computational chemistry workflow bridging **Molecular Mechanics / Molecular Dynamics (MM/MD)** packages (such as **Amber**) and **Quantum Mechanics (QM)** calculations in **Gaussian**. The pipeline prepares Gaussian input decks (`.gjf`) from MM/MD-generated PDB snapshots (`1.pdb`) and back-maps optimized Gaussian geometries (`output.gjf`) into updated full-system PDB structures (`10.pdb`) for subsequent MM/MD runs.

---

## Workflow Architecture (Iterative MM/MD ↔ QM Cycle)

The workflow alternates manually between **MM/MD simulations (e.g., Amber)**, **two master Bash orchestration scripts**, and **Gaussian**:

1. **MM/MD Simulation (e.g., Amber):** Generates the starting full-system PDB snapshot **`1.pdb`**.
2. **Forward Pass (`rc.sh`):** Progressively filters and formats `1.pdb` through `5.pdb`, assembling **`input.gjf`** for Gaussian.
3. **QM Calculation (Gaussian):** User runs Gaussian on `input.gjf` to produce **`output.gjf`**.
4. **Reverse Pass / Back-Mapping (`db.sh`):** Extracts updated coordinates from `output.gjf` and progressively reconstructs the full molecular system (`6.pdb` → `10.pdb`) using intermediate PDB checkpoints (`5.pdb` → `1.pdb`) as structural templates.
5. **Next MM/MD Stage & Iteration:** Feed **`10.pdb`** back into **Amber** (or your MM/MD engine) for the next minimization/dynamics step, export the resulting structure as the new **`1.pdb`**, and repeat for as many cycles as needed. If an update on the cutting/freezing scheme is necessary, use a new residues.txt.
```text
  ┌───── MM/MD ENGINE (e.g., Amber) ──────────────────────────────────────────┐
  │                                                                           │
  v                                                                           │
[1.pdb]                                                                    [10.pdb]
  │                                                                           ^
  ├──> (rc.sh) ──> 2.pdb ──> 3.pdb ──> 4.pdb ──> 5.pdb ──> [input.gjf]        │
  │ (1.py ─> 5.py)   │         │         │         │            │             │
  │                  │         │         │         │      (Run Gaussian)      │
  │                  │         │         │         │            │             │
  │                  │         │         │         │       [output.gjf]       │
  │                  │         │         │         │            │             │
  v                  v         v         v         v            v             │
10.pdb <──────── 9.pdb <── 8.pdb <── 7.pdb <── 6.pdb <─── (db.sh)             │
  │                                                      (I.py ─> VII.py)     │
  └────────────────────────────────────>──────────────────────────────────────┘
```
---

## Repository Structure

```text
.
├── Examples/
│   ├── cycle_1/          # Cycle 1 reference PDB/Gaussian structures + filename mapping (.txt)
│   └── cycle_2/          # Cycle 2 reference PDB/Gaussian structures + filename mapping (.txt)
├── Dbake/                # Workflow shell wrappers & Python coordinate-processing modules
│   ├── rc.sh             
│   ├── db.sh             
│   ├── 1.py              
│   ├── 2.py              
│   ├── 3.py              
│   ├── 4.py              
│   ├── 5.py             
│   ├── I.py              
│   ├── II.py              
│   ├── III.py            
│   ├── IV.py             
│   ├── V.py              
│   ├── VI.py             
│   └── VII.py            
├── .gitignore            # Excludes working-directory intermediates while preserving Examples/
└── README.md             # Project documentation
```

---

## `Examples/` Directory

The **`Examples/`** directory contains multi-cycle validation data organized into two consecutive refinement steps:

* **`Examples/cycle_1/`** — Reference input, intermediate, and output structures for the first MM/MD → QM → MM/MD cycle, accompanied by a **filename mapping `Notes-on-how-to-map-file-names_1.txt` file** showing how each descriptively named file corresponds to the pipeline's numbered filenames (`1.pdb`–`10.pdb`, `input.gjf`, `output.gjf`).
* **`Examples/cycle_2/`** — Reference structures for the second consecutive refinement cycle (starting from the updated coordinates produced at the end of Cycle 1), together with its own **filename mapping `Notes-on-how-to-map-file-names_2.txt` file**.
* **How to Use:** Consult the `.txt` mapping file inside `cycle_1/` or `cycle_2/` to identify which PDB corresponds to `1.pdb` (for testing `rc.sh`) or `1.pdb`–`5.pdb` and `output.gjf` (for testing `db.sh`), and copy them into your working directory under those expected script filenames.
* **Git Tracking:** The repository `.gitignore` ignores temporary run outputs (`[0-9].pdb`, `10.pdb`, `*.gjf`) in your working directory while preserving `Examples/cycle_1/`, `Examples/cycle_2/`, and all contained `.pdb`, `.gjf`, and `.txt` files.

---
## Prerequisites & Dependencies

* **OS / Shell:** Linux/macOS with Bash (`#!/bin/bash`)
* **Python:** Python 3.7+ (uses `typing`, `argparse`, `re`, `os`, `sys`)
* **External Computational Software:**
  * **MM/MD Package:** e.g., **Amber** (`ambertools` / `pmemd` / `sander` / `cpptraj` / `ambpdb`) to generate `1.pdb` and process `10.pdb`
  * **QM Package:** **Gaussian** to generate `output.gjf` from `input.gjf`
* **Python Packages:**
  * `numpy`
  * `pandas`

Install the required Python libraries:
```bash
pip install numpy pandas
```

Make both master scripts executable:
```bash
chmod +x Dbake/rc.sh Dbake/db.sh
```

---

## Required User-Prepared Files

Before running the pipeline, ensure the following files are present in your working directory:

| File | Source | Required By | Description |
| :--- | :--- | :--- | :--- |
| **`1.pdb`** | MM/MD Software (e.g., Amber) | `rc.sh`, `db.sh` | Starting full PDB structure exported from your MM/MD calculation for the current cycle. |
| **`residues.txt`** | User-prepared | `rc.sh`, `db.sh` | Guiding text/parameter file controlling atom selections, region definitions and freezing scheme across `1.py`–`5.py` and residue list/mapping used during coordinate reconstruction across `IV.py`–`VI.py`. |
| **`top.txt`** | User-prepared | `rc.sh` (`5.py`) | Gaussian header block (link0 commands, `#` route card, title, charge, and multiplicity). |
| **`bottom.txt`** | User-prepared | `rc.sh` (`5.py`) | Gaussian footer block (connectivity tables, extra basis sets, or pseudopotentials). |
| **`output.gjf`** | Gaussian | `db.sh` (`I.py`) | Completed Gaussian output file generated externally from `input.log`. |

---

## Usage Guide

### Step 1: Export Starting Structure from MM/MD (`1.pdb`)
Run your initial MM minimization or MD simulation in **Amber** (or your chosen MM/MD software) and export the target snapshot to the working directory as **`1.pdb`**.

### Step 2: Forward Preparation (`rc.sh`)
Generates intermediate PDB checkpoints (`2.pdb`–`5.pdb`) and builds the Gaussian input deck (`input.gjf`).

```bash
./rc.sh
```

* **Inputs:** `1.pdb`, `residues.txt`, `top.txt`, `bottom.txt`
* **Intermediate Files:** `2.pdb`, `3.pdb`, `4.pdb`, `5.pdb` *(keep these in the directory—they are required by `db.sh`)*
* **Primary Output:** `input.gjf`

### Step 3: Run QM Calculation in Gaussian (Manual External Step)
Submit `input.gjf` to **Gaussian** using your cluster or local environment, and save the resulting output file in the working directory as **`output.gjf`**.

### Step 4: Coordinate Extraction & Back-Mapping (`db.sh`)
Parses geometries from `input.gjf` and `output.gjf`, processes coordinate updates, and maps the QM-refined geometry back onto the full MM/MD PDB hierarchy.

> **Important:** Before running `db.sh` on a new molecular system, inspect the problem-specific flags passed to `II.py` inside `db.sh` (see [Script Reference](#script-reference) below).

```bash
./db.sh
```

* **Inputs:** `input.gjf`, `output.gjf`, `1.pdb`–`5.pdb`, `residues.txt`
* **Intermediate Files:** `old.txt`, `new.txt`, `new.txt.DBed`, `6.pdb`, `7.pdb`, `8.pdb`, `9.pdb`
* **Primary Output:** `10.pdb` (updated full-system PDB structure ready for MM/MD)

### Step 5: Return `10.pdb` to MM/MD & Advance to the Next Cycle
1. Archive the current cycle's files into a backup folder (e.g., `mkdir cycle_01 && cp *.pdb *.gjf cycle_01/`).
2. Feed **`10.pdb`** into **Amber** to relax or propagate the updated system.
3. Export the new MM/MD output structure as **`1.pdb`** and repeat from **Step 2** for as many cycles as needed.

---

## Script Reference

### Forward Pipeline (`rc.sh`)

| Execution Order | Script | Arguments / Inputs | Output | Role |
| :---: | :--- | :--- | :--- | :--- |
| **1** | `1.py` | `1.pdb residues.txt` | `2.pdb` | Selection of the residues in the `1.pdb`, guided by `residues.txt`. |
| **2** | `2.py` | `2.pdb residues.txt` | `3.pdb` | Further filtration of atoms in `2.pdb`, guided by `residues.txt`. |
| **3** | `3.py` | `3.pdb residues.txt` | `4.pdb` | Transmutation of the end residues in `3.pdb`, guided by `residues.txt`. |
| **4** | `4.py` | `4.pdb residues.txt` | `5.pdb` | Rescale the distances of hydrogen centers used for capping in `4.pdb`, guided by `residues.txt`. |
| **5** | `5.py` | `5.pdb residues.txt top.txt bottom.txt` | `input.gjf` | Converts `5.pdb` coordinates into a complete Gaussian `.gjf` file including the freezing scheme, guided by `residues.txt`. |

### Reverse / Back-Mapping Pipeline (`db.sh`)

| Execution Order | Script | Arguments / Inputs | Output | Role |
| :---: | :--- | :--- | :--- | :--- |
| **1** | `I.py` | `input.gjf old.txt 3 4 5` | `old.txt` | Extracts reference coordinates (columns `3 4 5`) from `input.gjf`. |
| **2** | `I.py` | `output.gjf new.txt 3 4 5` | `new.txt` | Extracts updated QM coordinates (columns `3 4 5`) from `output.gjf`. |
| **3** | `II.py` | `-o old.txt -n new.txt -0 <val> -1 <val> -2 <val> -3 <val>` | `new.txt.DBed` | Compares/transforms old and new coordinates using problem-specific indices: atomic numbers (`{<val>}`) of the selected frozen centers (in the `input.gjf`) for building the transformation matrix. |
| **4** | `III.py` | `5.pdb new.txt.DBed` | `6.pdb` | Injects updated coordinates from `new.txt.DBed` back into `5.pdb`. |
| **5** | `IV.py` | `4.pdb 6.pdb residues.txt` | `7.pdb` | Reverts capping hydrogen distances in `6.pdb` back to their values in `4.pdb`, guided by `residues.txt`. |
| **6** | `V.py` | `3.pdb 7.pdb residues.txt` | `8.pdb` | Reverts the transmutation in `7.pdb` back to the original centers in `3.pdb`, guided by `residues.txt`. |
| **7** | `VI.py` | `2.pdb 8.pdb residues.txt` | `9.pdb` | Restores the filtered off centers in `8.pdb` using `2.pdb`, guided by `residues.txt`. |
| **8** | `VII.py` | `1.pdb 9.pdb` | `10.pdb` | Updates the active coordinates in `1.pdb`using `9.pdb` for downstream Amber processing. |

---

## Operational Notes & Best Practices

* **Do Not Delete Intermediate `.pdb` Files Between Stages:** `db.sh` relies directly on `1.pdb` through `5.pdb` generated during `rc.sh` to map coordinates back out layer by layer.
* **Customizing `II.py` Flags:** In `db.sh`, the arguments `-0 <val> -1 <val> -2 <val> -3 <val>` are the atom numbers as in the `input.gjf`. Update these values whenever you change molecular systems. In the examples the following flags are used: -0 1 -1 592 -2 420 -3 465.
* **Error Checking:** Because the master Bash scripts run commands sequentially without `set -e` by default, verify that each intermediate file (`2.pdb`–`5.pdb`, `new.txt.DBed`, `6.pdb`–`10.pdb`) is non-empty if `input.gjf` or `10.pdb` looks unexpected.
* **Keep `Examples/` and `Dbake/` Clean:** Run production calculations inside a dedicated working directory (such as `work/`) so `Examples/` and `Dbake/` remain unmodified.
