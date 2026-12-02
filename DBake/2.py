#!/usr/bin/env python3
"""
extract_filtered_atoms.py

Keep / delete atoms in a PDB according to a filter file.
The filter file may contain many columns – only the first two are used:
    <res_num>  <keyword>

Supported keywords (case-insensitive):
    all    – keep everything (no change)
    bb     – keep backbone + CB :  CA, HA, C, N, CB, O, H
    sc     – delete side-chain O and H
    N-sc   – delete N-terminal O
    C-sc   – delete C-terminal H
    N-bb   – keep N-terminal backbone + CB : CA, HA, C, N, CB, H
    C-bb   – keep C-terminal backbone + CB : CA, HA, C, N, CB, O

Command line:
    python extract_filtered_atoms.py <input_pdb> <filter_file> <output_pdb> [--chain <ID>]
"""

import argparse
import os
import sys
from typing import Dict, List, Set
from typing import Dict, List, Tuple, Optional, Set


# ----------------------------------------------------------------------
# 1. Define the atom sets for each keyword (all keys lowercase)
# ----------------------------------------------------------------------
ATOM_SETS = {
    "all":   None,  # special: keep everything
    "bb":    {"CA", "HA", "C", "N", "CB", "O", "H"},
    "sc":    {"O", "H"},           # atoms to delete
    "n-sc":  {"O"},
    "c-sc":  {"H"},
    "n-bb":  {"CA", "HA", "C", "N", "CB", "H"},
    "c-bb":  {"CA", "HA", "C", "N", "CB", "O"},
}
# ----------------------------------------------------------------------
# 2. Parse the filter file – case-insensitive keywords
# ----------------------------------------------------------------------
def parse_filter_file(filter_path: str) -> Dict[int, Tuple[str, Set[str]]]:
    """
    Returns: res_num → (action, atom_set)
    action is "keep_all", "keep", or "delete"
    """
    if not os.path.exists(filter_path):
        sys.exit(f"Error: filter file '{filter_path}' not found.")

    rules: Dict[int, Tuple[str, Set[str]]] = {}

    with open(filter_path, "r") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 2:
                print(f"Warning: line {lineno} has <2 columns – skipping.")
                continue

            try:
                res_num = int(parts[0])
            except ValueError:
                print(f"Warning: line {lineno} – cannot convert '{parts[0]}' to int.")
                continue

            # Normalize keyword to lowercase
            keyword = parts[1].strip().lower()

            if keyword == "all":
                rules[res_num] = ("keep_all", set())
                continue

            if keyword not in ATOM_SETS:
                print(f"Warning: line {lineno} – unknown keyword '{parts[1]}' – skipping.")
                continue

            keep_set = ATOM_SETS[keyword]

            # Special logic for keywords that delete instead of keep
            if keyword in ("sc", "n-sc", "c-sc"):
                # These delete the listed atoms
                rules[res_num] = ("delete", keep_set)
            else:
                # Others keep the listed atoms
                rules[res_num] = ("keep", keep_set)

    return rules
# ----------------------------------------------------------------------
# 3. Apply the rules to the PDB
# ----------------------------------------------------------------------
def apply_filters(pdb_in: str,
                  rules: Dict[int, Tuple[str, Set[str]]],
                  pdb_out: str,
                  chain_id: str | None = None) -> None:
    if not os.path.exists(pdb_in):
        sys.exit(f"Error: input PDB '{pdb_in}' not found.")

    kept = 0
    with open(pdb_in, "r") as fin, open(pdb_out, "w") as fout:
        for line in fin:
            if not line.startswith(("ATOM ", "HETATM")):
                fout.write(line)               # preserve TER, HEADER, etc.
                continue

            try:
                line_chain = line[21].strip()
                res_num    = int(line[22:26].strip())
                atom_name  = line[12:16].strip()
            except (ValueError, IndexError):
                fout.write(line)               # malformed – keep it
                continue

            if chain_id is not None and line_chain != chain_id:
                continue

            # --------------------------------------------------------------
            # Default: keep the line unless a rule says otherwise
            # --------------------------------------------------------------
            keep = True

            if res_num in rules:
                action, atom_set = rules[res_num]

                if action == "keep_all":
                    keep = True

                elif action == "keep":
                    keep = atom_name in atom_set

                elif action == "delete":
                    keep = atom_name not in atom_set

            if keep:
                fout.write(line)
                kept += 1

    print(f"Kept {kept} atom records → '{pdb_out}'.")
# ----------------------------------------------------------------------
# 4. Command-line interface
# ----------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Filter atoms in a PDB using a two-column filter file."
    )
    parser.add_argument("input_pdb", help="Input PDB file")
    parser.add_argument("filter_file", help="Filter file (res_num  keyword  …)")
    parser.add_argument("output_pdb", help="Output PDB file")
    parser.add_argument("--chain", help="Optional chain ID (e.g. 'A')", default=None)

    args = parser.parse_args()

    rules = parse_filter_file(args.filter_file)
    apply_filters(args.input_pdb, rules, args.output_pdb, args.chain)
if __name__ == "__main__":
    main()


