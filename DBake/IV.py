#!/usr/bin/env python3
"""
unscale_coordinates.py

EXACTLY REVERSES rescale_coordinates.py using the ORIGINAL PDB.
NO BLANK LINES — preserves exact formatting and line spacing.

Input:
  1. original.pdb     → PDB before any modification
  2. modified.pdb     → output of rescale_coordinates.py
  3. rescale.txt      → same file used to modify
  4. output.pdb       → restored PDB with original coordinates

Features:
  - Uses original coordinates → 100% accurate
  - Uses rescale.txt to know which atoms to restore
  - Preserves EXACT line order, spacing, and formatting
  - NO BLANK LINES
"""

import argparse
import os
import sys
import re
from typing import Dict, Tuple, List, Optional


# ----------------------------------------------------------------------
# 1. Parse rescale.txt → res_num → (atoms_to_restore, ref_atom, target_dist)
# ----------------------------------------------------------------------
DEFAULT_REF = "CA"
DEFAULT_TARGET_DIST = 1.089

ATOM_GROUPS = {
    "all":   set(),
    "bb":    {"H1"},
    "sc":    {"H1", "H2"},
    "n-sc":  {"H1"},
    "c-sc":  {"H2"},
    "n-bb":  {"H1", "H2"},
    "c-bb":  {"H2", "H1"},
}

def parse_rescale_file(path: str) -> Dict[int, Tuple[set, str, float]]:
    if not os.path.exists(path):
        sys.exit(f"Error: rescale file '{path}' not found.")

    rules = {}
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 3:
                continue
            try:
                res_num = int(parts[0])
            except ValueError:
                continue

            group = parts[1].strip().lower()
            if group not in ATOM_GROUPS or group == "all":
                continue

            col3 = parts[2].strip()
            if col3.lower() == "def":
                ref, target_dist = DEFAULT_REF, DEFAULT_TARGET_DIST
            else:
                m = re.match(r"^([A-Za-z]+)-([\d.]+)$", col3)
                if not m:
                    ref, target_dist = DEFAULT_REF, DEFAULT_TARGET_DIST
                else:
                    ref = m.group(1).upper()
                    try:
                        target_dist = float(m.group(2))
                    except:
                        target_dist = DEFAULT_TARGET_DIST

            rules[res_num] = (ATOM_GROUPS[group], ref, target_dist)
    return rules


# ----------------------------------------------------------------------
# 2. Read PDB preserving EXACT original lines (including trailing spaces)
# ----------------------------------------------------------------------
def read_pdb_with_order(pdb_path: str) -> List[Tuple[str, Optional[int], Optional[str], Optional[List[float]]]]:
    if not os.path.exists(pdb_path):
        sys.exit(f"Error: PDB file '{pdb_path}' not found.")

    records = []
    with open(pdb_path, "r") as f:
        for raw_line in f:
            # Keep raw_line exactly as-is (including \n at end? No — f reads without \n)
            # But we preserve trailing spaces
            if not raw_line.startswith(("ATOM ", "HETATM")):
                records.append((raw_line.rstrip("\n"), None, None, None))
                continue
            try:
                res_num   = int(raw_line[22:26])
                atom_name = raw_line[12:16].strip()
                x = float(raw_line[30:38])
                y = float(raw_line[38:46])
                z = float(raw_line[46:54])
                records.append((raw_line.rstrip("\n"), res_num, atom_name, [x, y, z]))
            except (ValueError, IndexError):
                records.append((raw_line.rstrip("\n"), None, None, None))
    return records


# ----------------------------------------------------------------------
# 3. Build original coordinate map
# ----------------------------------------------------------------------
def build_coord_map(records: List[Tuple[str, Optional[int], Optional[str], Optional[List[float]]]]) -> Dict[Tuple[int, str], List[float]]:
    coord_map = {}
    for _, res_num, atom_name, coord in records:
        if res_num is not None and atom_name is not None and coord is not None:
            coord_map[(res_num, atom_name)] = coord
    return coord_map


# ----------------------------------------------------------------------
# 4. Restore coordinates — preserve original line text
# ----------------------------------------------------------------------
def restore_coordinates(
    modified_records: List[Tuple[str, Optional[int], Optional[str], Optional[List[float]]]],
    original_coord_map: Dict[Tuple[int, str], List[float]],
    rules: Dict[int, Tuple[set, str, float]],
    output_pdb: str
) -> List[str]:
    restored = 0
    output_lines = []

    for raw_line, res_num, atom_name, _ in modified_records:
        if res_num is None or atom_name is None:
            output_lines.append(raw_line)  # Keep exactly as read
            continue

        key = (res_num, atom_name)
        restored_this = False

        for res_rule, (atoms_to_restore, _, _) in rules.items():
            if res_num == res_rule and atom_name in atoms_to_restore:
                if key in original_coord_map:
                    x, y, z = original_coord_map[key]
                    # Reconstruct coordinate field exactly
                    coord_field = f"{x:8.3f}{y:8.3f}{z:8.3f}"
                    new_line = raw_line[:30] + coord_field + raw_line[54:]
                    output_lines.append(new_line)
                    restored += 1
                    restored_this = True
                break

        if not restored_this:
            output_lines.append(raw_line)  # Unchanged

    print(f"Restored {restored} atom coordinates from original PDB → '{output_pdb}'")
    return output_lines


# ----------------------------------------------------------------------
# 5. Main
# ----------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="EXACT reverse of rescale_coordinates.py — NO BLANK LINES"
    )
    parser.add_argument("original_pdb",  help="Original PDB (before rescale)")
    parser.add_argument("modified_pdb",  help="Modified PDB (output of rescale_coordinates.py)")
    parser.add_argument("rescale_file",  help="Same rescale.txt used to modify")
    parser.add_argument("output_pdb",    help="Output PDB with original coordinates restored")
    args = parser.parse_args()

    rules = parse_rescale_file(args.rescale_file)
    original_records = read_pdb_with_order(args.original_pdb)
    modified_records = read_pdb_with_order(args.modified_pdb)
    original_coord_map = build_coord_map(original_records)
    output_lines = restore_coordinates(modified_records, original_coord_map, rules, args.output_pdb)

    with open(args.output_pdb, "w") as f:
        for line in output_lines:
            f.write(line + "\n")  # Only one \n per line

    print(f"Done! Output saved to '{args.output_pdb}' (no blank lines)")


if __name__ == "__main__":
    main()

