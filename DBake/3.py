#!/usr/bin/env python3
"""
change_atom_types.py

Change atom types AND element symbols in a PDB.
Accepts multi-column atom_types.txt – only first two columns used:
    <res_num>  <keyword>

Keywords (case-insensitive):
    all    – do nothing
    bb     – change CB → H1, element → H
    sc     – change C → H1, N → H2, element → H
    n-sc   – change C → H1, element → H
    c-sc   – change N → H2, element → H
    n-bb   – change C → H1, CB → H2, element → H
    c-bb   – change N → H2, CB → H1, element → H

Command line:
    python change_atom_types.py <input_pdb> <atom_types_file> <output_pdb> [--chain <ID>]
"""

import argparse
import os
import sys
from typing import Dict, Tuple


# ----------------------------------------------------------------------
# 1. Define mapping: keyword → {old_atom: (new_atom_name, new_element)}
# ----------------------------------------------------------------------
# All keys are lowercase
MAPPING_RULES = {
    "all":   {},
    "bb":    {"CB": ("H1", "H")},
    "sc":    {"C": ("H1", "H"), "N": ("H2", "H")},
    "n-sc":  {"C": ("H1", "H")},
    "c-sc":  {"N": ("H2", "H")},
    "n-bb":  {"C": ("H1", "H"), "CB": ("H2", "H")},
    "c-bb":  {"N": ("H2", "H"), "CB": ("H1", "H")},
}


# ----------------------------------------------------------------------
# 2. Parse atom_types.txt – robust to extra columns + case-insensitive
# ----------------------------------------------------------------------
def parse_atom_types_file(types_path: str) -> Dict[int, Dict[str, Tuple[str, str]]]:
    if not os.path.exists(types_path):
        sys.exit(f"Error: atom types file '{types_path}' not found.")

    rules: Dict[int, Dict[str, Tuple[str, str]]] = {}

    with open(types_path, "r") as f:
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
                print(f"Warning: line {lineno} – invalid residue number '{parts[0]}'.")
                continue

            # Make keyword case-insensitive
            keyword = parts[1].strip().lower()

            if keyword not in MAPPING_RULES:
                print(f"Warning: line {lineno} – unknown keyword '{parts[1]}' – skipping.")
                continue

            rules[res_num] = MAPPING_RULES[keyword]

    return rules


# ----------------------------------------------------------------------
# 3. Apply changes to both atom name and element
# ----------------------------------------------------------------------
def change_atom_types(pdb_in: str,
                      rules: Dict[int, Dict[str, Tuple[str, str]]],
                      pdb_out: str,
                      chain_id: str | None = None) -> None:
    if not os.path.exists(pdb_in):
        sys.exit(f"Error: input PDB '{pdb_in}' not found.")

    changed = 0
    with open(pdb_in, "r") as fin, open(pdb_out, "w") as fout:
        for line in fin:
            if not line.startswith(("ATOM ", "HETATM")):
                fout.write(line)
                continue

            try:
                line_chain = line[21].strip()
                res_num = int(line[22:26])
                atom_name = line[12:16].strip()
                element = line[76:78].strip() or atom_name[0]  # fallback
            except (ValueError, IndexError):
                fout.write(line)
                continue

            if chain_id and line_chain != chain_id:
                fout.write(line)
                continue

            new_atom_name = atom_name
            new_element = element

            if res_num in rules:
                mapping = rules[res_num]
                # Atom names in PDB are usually uppercase → compare uppercase
                upper_atom = atom_name.upper()
                for old_upper, (new_name, new_elem) in mapping.items():
                    if upper_atom == old_upper:
                        new_atom_name = new_name
                        new_element = new_elem
                        changed += 1
                        break

            # Rebuild line
            new_line = (
                line[:12] +
                f"{new_atom_name:<4}" +
                line[16:76] +
                f"{new_element:>2}" +
                line[78:]
            )
            fout.write(new_line)

    print(f"Applied {changed} change(s) → '{pdb_out}'.")


# ----------------------------------------------------------------------
# 4. Command-line interface
# ----------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Change atom types and element symbols in a PDB using a two-column mapping file."
    )
    parser.add_argument("input_pdb", help="Input PDB file")
    parser.add_argument("atom_types_file", help="File with res_num and keyword (first two cols)")
    parser.add_argument("output_pdb", help="Output PDB file")
    parser.add_argument("--chain", help="Optional chain ID (e.g. 'A')", default=None)

    args = parser.parse_args()

    rules = parse_atom_types_file(args.atom_types_file)
    change_atom_types(args.input_pdb, rules, args.output_pdb, args.chain)


if __name__ == "__main__":
    main()

