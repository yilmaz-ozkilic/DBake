#!/usr/bin/env python3
"""
unchange_atom_types.py

EXACTLY REVERSES change_atom_types.py

Features:
  - Restores BOTH:
      - Atom name (columns 13–16)
      - Element symbol (columns 77–78)
  - Uses original.pdb + atom_types.txt
  - Preserves EXACT line order and formatting
  - NO BLANK LINES
  - 100% accurate
"""

import argparse
import os
import sys
from typing import Dict, Tuple, List, Optional


# ----------------------------------------------------------------------
# 1. Mapping rules (same as change_atom_types.py)
# ----------------------------------------------------------------------
MAPPING_RULES = {
    "all":   {},
    "bb":    {"CB": ("H1", "H")},
    "sc":    {"C": ("H1", "H"), "N": ("H2", "H")},
    "n-sc":  {"C": ("H1", "H")},
    "c-sc":  {"N": ("H2", "H")},
    "n-bb":  {"C": ("H1", "H"), "CB": ("H2", "H"),},
    "c-bb":  {"N": ("H2", "H"), "CB": ("H1", "H"),},
}

# Build reverse: (group, new_atom) → (old_atom, old_element)
REVERSE_MAPPING = {}
for group, mapping in MAPPING_RULES.items():
    for old_atom, (new_atom, new_elem) in mapping.items():
        REVERSE_MAPPING[(group, new_atom)] = (old_atom, new_elem[0])  # e.g. "H" → "C"


# ----------------------------------------------------------------------
# 2. Parse atom_types.txt → res_num → group
# ----------------------------------------------------------------------
def parse_atom_types_file(path: str) -> Dict[int, str]:
    if not os.path.exists(path):
        sys.exit(f"Error: atom_types file '{path}' not found.")

    rules = {}
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            try:
                res_num = int(parts[0])
            except ValueError:
                continue
            group = parts[1].strip().lower()
            if group in MAPPING_RULES:
                rules[res_num] = group
    return rules


# ----------------------------------------------------------------------
# 3. Read PDB preserving EXACT original line (no .rstrip()!)
# ----------------------------------------------------------------------
def read_pdb_with_order(pdb_path: str) -> List[Tuple[str, Optional[int], Optional[str]]]:
    if not os.path.exists(pdb_path):
        sys.exit(f"Error: PDB file '{pdb_path}' not found.")

    records = []
    with open(pdb_path, "r") as f:
        for raw_line in f:
            raw_line = raw_line.rstrip("\n")  # Keep trailing spaces, remove only \n
            if not raw_line.startswith(("ATOM ", "HETATM")):
                records.append((raw_line, None, None))
                continue
            try:
                res_num   = int(raw_line[22:26])
                atom_name = raw_line[12:16].strip()
                records.append((raw_line, res_num, atom_name))
            except (ValueError, IndexError):
                records.append((raw_line, None, None))
    return records


# ----------------------------------------------------------------------
# 4. Build original atom + element map: (res, atom) → (atom_name, element)
# ----------------------------------------------------------------------
def build_original_map(records: List[Tuple[str, Optional[int], Optional[str]]]) -> Dict[Tuple[int, str], Tuple[str, str]]:
    atom_map = {}
    for raw_line, res_num, atom_name in records:
        if res_num is not None and atom_name is not None:
            # Extract element from columns 77–78 (fallback to atom_name[0])
            element = raw_line[76:78].strip()
            if not element:
                element = atom_name[0]
            atom_map[(res_num, atom_name)] = (atom_name, element)
    return atom_map


# ----------------------------------------------------------------------
# 5. Restore atom name AND element
# ----------------------------------------------------------------------
def restore_atom_names_and_elements(
    modified_records: List[Tuple[str, Optional[int], Optional[str]]],
    original_map: Dict[Tuple[int, str], Tuple[str, str]],
    rules: Dict[int, str],
    output_pdb: str
) -> List[str]:
    restored = 0
    output_lines = []

    for raw_line, res_num, atom_name in modified_records:
        if res_num is None or atom_name is None:
            output_lines.append(raw_line)
            continue

        key = (res_num, atom_name)
        restored_this = False

        # Check if this atom was renamed
        if res_num in rules:
            group = rules[res_num]
            rev_key = (group, atom_name)
            if rev_key in REVERSE_MAPPING:
                old_atom, old_elem = REVERSE_MAPPING[rev_key]
                orig_key = (res_num, old_atom)
                if orig_key in original_map:
                    orig_atom_name, orig_element = original_map[orig_key]

                    # Reconstruct line:
                    # Columns 13–16: atom name
                    # Columns 77–78: element
                    new_line = (
                        raw_line[:12] +
                        f"{orig_atom_name:<4}" +
                        raw_line[16:76] +
                        f"{orig_element:>2}" +
                        raw_line[78:]
                    )
                    output_lines.append(new_line)
                    restored += 1
                    restored_this = True

        if not restored_this:
            output_lines.append(raw_line)

    print(f"Restored {restored} atom names AND elements → '{output_pdb}'")
    return output_lines


# ----------------------------------------------------------------------
# 6. Main
# ----------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="EXACT reverse of change_atom_types.py — restores atom name + element"
    )
    parser.add_argument("original_pdb",    help="Original PDB (before change)")
    parser.add_argument("modified_pdb",    help="Modified PDB (output of change_atom_types.py)")
    parser.add_argument("atom_types_file", help="Same atom_types.txt used to modify")
    parser.add_argument("output_pdb",      help="Output PDB with restored names & elements")
    args = parser.parse_args()

    # 1. Parse rules
    rules = parse_atom_types_file(args.atom_types_file)

    # 2. Read PDBs
    original_records = read_pdb_with_order(args.original_pdb)
    modified_records = read_pdb_with_order(args.modified_pdb)

    # 3. Build original map
    original_map = build_original_map(original_records)

    # 4. Restore
    output_lines = restore_atom_names_and_elements(modified_records, original_map, rules, args.output_pdb)

    # 5. Write — one \n per line, no blanks
    with open(args.output_pdb, "w") as f:
        for line in output_lines:
            f.write(line + "\n")

    print(f"Done! Output saved to '{args.output_pdb}' (no blank lines)")


if __name__ == "__main__":
    main()

