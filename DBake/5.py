#!/usr/bin/env python3
"""
create_flags.py — PRESERVES ORIGINAL PDB LINE ORDER

Output:
    <header.txt>
    <element>   <flag>   <x>   <y>   <z>
    <footer.txt>

* Order of ATOM/HETATM lines = EXACTLY as in input PDB
* Only flags are added based on rules
"""

import argparse
import sys
from typing import Dict, List, Tuple


# ----------------------------------------------------------------------
# 1. Parse rules: res_num (col1) → rule (col4)
# ----------------------------------------------------------------------
def parse_rules(rules_path: str) -> Dict[int, str]:
    if not os.path.exists(rules_path):
        sys.exit(f"Error: rules file '{rules_path}' not found.")
    rules = {}
    with open(rules_path, "r") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 4:
                print(f"Warning: line {line_no} has <4 columns – skipping.")
                continue
            try:
                res_num = int(parts[0])
            except ValueError:
                continue
            rule = parts[3].strip().lower()
            valid_rules = {
                "non", "free", "sc", "non-bb", "n-non", "c-non",
                "bb", "c-end", "n-end", "no-c", "no-n"
            }
            if rule not in valid_rules:
                print(f"Warning: line {line_no} – unknown rule '{parts[3]}' – skipping.")
                continue
            rules[res_num] = rule
    return rules

# ----------------------------------------------------------------------
# 2. Flag logic
# ----------------------------------------------------------------------
BACKBONE_ATOMS = {"CA", "HA", "C", "N", "O", "H"}
N_NON_ATOMS    = {"CA", "N", "H"}
C_NON_ATOMS    = {"CA", "C", "O"}
C_END_ATOMS    = {"C", "O"}
N_END_ATOMS    = {"N", "H"}

def get_flag(atom_name: str, rule: str) -> int:
    if rule == "non":
        return -1
    if rule == "free":
        return 0
    if rule == "sc":
        return -1 if atom_name == "CA" else 0
    if rule == "non-bb":
        return -1 if atom_name in BACKBONE_ATOMS else 0
    if rule == "n-non":
        return -1 if atom_name in N_NON_ATOMS else 0
    if rule == "c-non":
        return -1 if atom_name in C_NON_ATOMS else 0
    if rule == "bb":
        return 0 if atom_name in BACKBONE_ATOMS else -1
    if rule == "c-end":
        return 0 if atom_name in C_END_ATOMS else -1
    if rule == "n-end":
        return 0 if atom_name in N_END_ATOMS else -1
    if rule == "no-c":
        return -1 if atom_name in C_END_ATOMS else 0
    if rule == "no-c":
        return -1 if atom_name in N_END_ATOMS else 0
    return 0


# ----------------------------------------------------------------------
# 3. Read PDB and store atom info IN ORIGINAL ORDER
# ----------------------------------------------------------------------
def read_pdb_ordered(pdb_path: str, rules: Dict[int, str]) -> List[str]:
    """
    Returns list of output lines in original PDB order.
    Only ATOM/HETATM lines are processed.
    """
    if not os.path.exists(pdb_path):
        sys.exit(f"Error: PDB file '{pdb_path}' not found.")

    output_lines = []
    with open(pdb_path, "r") as f:
        for line in f:
            if not line.startswith(("ATOM ", "HETATM")):
                continue
            try:
                res_num   = int(line[22:26])
                atom_name = line[12:16].strip()
                element   = line[76:78].strip()
                if not element:
                    element = atom_name[0] if atom_name else "X"
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])

                # Get rule for this residue (default: free)
                rule = rules.get(res_num, "free")
                flag = get_flag(atom_name, rule)

                # Build output line
                out_line = f"{element:<2}   {flag:2d}   {x:8.3f}   {y:8.3f}   {z:8.3f}"
                output_lines.append(out_line)
            except (ValueError, IndexError):
                continue  # skip malformed lines
    return output_lines


# ----------------------------------------------------------------------
# 4. Copy header/footer
# ----------------------------------------------------------------------
def copy_text(src_path: str, output_lines: List[str]) -> None:
    if not os.path.exists(src_path):
        sys.exit(f"Error: auxiliary file '{src_path}' not found.")
    with open(src_path, "r") as f:
        for line in f:
            output_lines.append(line.rstrip("\n"))


# ----------------------------------------------------------------------
# 5. Main
# ----------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate ELEMENT + flag + xyz — PRESERVES ORIGINAL PDB ORDER"
    )
    parser.add_argument("pdb_file",     help="Input PDB")
    parser.add_argument("rules_file",   help="Res num (col1), rule (col4)")
    parser.add_argument("header_file",  help="Text to prepend")
    parser.add_argument("footer_file",  help="Text to append")
    parser.add_argument("output_file",  help="Output file")
    args = parser.parse_args()

    # Load rules
    rules = parse_rules(args.rules_file)

    # Build table in original order
    table_lines = read_pdb_ordered(args.pdb_file, rules)

    # Assemble final output
    final_lines = []
    copy_text(args.header_file, final_lines)
    final_lines.extend(table_lines)
    copy_text(args.footer_file, final_lines)

    # Write
    with open(args.output_file, "w") as f:
        for line in final_lines:
            f.write(line + "\n")

    print(f"Success: '{args.output_file}' created with {len(table_lines)} atom lines (original order preserved).")


if __name__ == "__main__":
    import os
    main()

