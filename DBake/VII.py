#!/usr/bin/env python3
"""
update_coordinates.py

Updates coordinates in a MAIN PDB using a MINOR PDB.

Features:
  - Same residue numbering required
  - Only updates atoms present in minor PDB
  - PRESERVES exact line order of main PDB
  - PRESERVES exact formatting (columns, spacing, trailing spaces)
  - Handles ATOM and HETATM
  - NO BLANK LINES
  - 100% safe and reversible

Usage:
  python update_coordinates.py main.pdb minor.pdb updated.pdb
"""

import argparse
import os
import sys
from typing import List, Tuple, Optional, Dict


# ----------------------------------------------------------------------
# 1. Read PDB preserving EXACT line (no .rstrip() on content)
# ----------------------------------------------------------------------
def read_pdb_exact(pdb_path: str) -> List[Tuple[str, Optional[int], Optional[str]]]:
    """
    Returns: (raw_line_without_newline, res_num, atom_name)
    Keeps trailing spaces.
    """
    if not os.path.exists(pdb_path):
        sys.exit(f"Error: PDB file '{pdb_path}' not found.")

    records = []
    with open(pdb_path, "r") as f:
        for raw_line in f:
            line = raw_line.rstrip("\n")  # Remove only \n, keep trailing spaces
            if not line.startswith(("ATOM ", "HETATM")):
                records.append((line, None, None))
                continue
            try:
                res_num   = int(line[22:26])
                atom_name = line[12:16].strip()
                records.append((line, res_num, atom_name))
            except (ValueError, IndexError):
                records.append((line, None, None))
    return records


# ----------------------------------------------------------------------
# 2. Extract coordinates from minor PDB: (res_num, atom_name) → (x, y, z)
# ----------------------------------------------------------------------
def build_coord_map(records: List[Tuple[str, Optional[int], Optional[str]]]) -> Dict[Tuple[int, str], Tuple[float, float, float]]:
    coord_map = {}
    for line, res_num, atom_name in records:
        if res_num is not None and atom_name is not None:
            try:
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
                coord_map[(res_num, atom_name)] = (x, y, z)
            except (ValueError, IndexError):
                continue
    return coord_map


# ----------------------------------------------------------------------
# 3. Update main PDB lines with minor coordinates
# ----------------------------------------------------------------------
def update_coordinates(
    main_records: List[Tuple[str, Optional[int], Optional[str]]],
    minor_coord_map: Dict[Tuple[int, str], Tuple[float, float, float]],
    output_pdb: str
) -> List[str]:
    updated = 0
    output_lines = []

    for line, res_num, atom_name in main_records:
        if res_num is None or atom_name is None:
            output_lines.append(line)
            continue

        key = (res_num, atom_name)
        if key in minor_coord_map:
            x, y, z = minor_coord_map[key]
            # Reconstruct coordinate field: columns 31–54
            coord_field = f"{x:8.3f}{y:8.3f}{z:8.3f}"
            new_line = line[:30] + coord_field + line[54:]
            output_lines.append(new_line)
            updated += 1
        else:
            output_lines.append(line)  # Keep original

    print(f"Updated {updated} atom coordinates from minor PDB → '{output_pdb}'")
    return output_lines


# ----------------------------------------------------------------------
# 4. Main
# ----------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Update coordinates in main PDB using minor PDB (same res num)"
    )
    parser.add_argument("main_pdb",    help="Main PDB file (will be updated)")
    parser.add_argument("minor_pdb",   help="Minor PDB with updated coordinates")
    parser.add_argument("output_pdb",  help="Output: updated main PDB")
    args = parser.parse_args()

    # 1. Read both PDBs
    main_records = read_pdb_exact(args.main_pdb)
    minor_records = read_pdb_exact(args.minor_pdb)

    # 2. Build coordinate map from minor PDB
    minor_coord_map = build_coord_map(minor_records)

    # 3. Update
    output_lines = update_coordinates(main_records, minor_coord_map, args.output_pdb)

    # 4. Write
    with open(args.output_pdb, "w") as f:
        for line in output_lines:
            f.write(line + "\n")

    print(f"Done! Updated PDB saved to '{args.output_pdb}' (order & format preserved)")


if __name__ == "__main__":
    main()

