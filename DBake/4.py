#!/usr/bin/env python3
"""
rescale_coordinates.py

SET distance of H1/H2 from reference atom to a FIXED value (e.g., CA-1.089 → distance = 1.089 Å).

rescale.txt (first 3 columns):
    <res_num>  <group>  <ref>-<distance>  or  def

group → atoms to reposition:
    all     → do nothing
    bb      → H1
    sc      → H1, H2
    N-sc    → H1
    C-sc    → H2
    N-bb    → H1, H2
    C-bb    → H2, H2

ref-distance:
    CA-1.089  → set distance to 1.089 Å
    N-1.000   → set distance to 1.000 Å
    def       → use default: CA-1.089

Tested with sample5.txt
"""

import argparse
import os
import sys
import re
from typing import Dict, Tuple, Set


# Default
DEFAULT_REF = "CA"
DEFAULT_DISTANCE = 1.089


# Map group → atoms to reposition
ATOM_GROUPS = {
    "all":   set(),
    "bb":    {"H1"},
    "sc":    {"H1", "H2"},
    "n-sc":  {"H1"},
    "c-sc":  {"H2"},
    "n-bb":  {"H1", "H2"},
    "c-bb":  {"H1", "H2"},
}


def parse_rescale_file(path: str) -> Dict[int, Tuple[Set[str], str, float]]:
    if not os.path.exists(path):
        sys.exit(f"Error: rescale file '{path}' not found.")

    rules = {}
    with open(path, "r") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 3:
                print(f"Warning: line {lineno} <3 cols – skipping.")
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
                ref, dist = DEFAULT_REF, DEFAULT_DISTANCE
            else:
                m = re.match(r"^([A-Za-z]+)-([\d.]+)$", col3)
                if not m:
                    print(f"Warning: line {lineno} – invalid format '{col3}' → using def.")
                    ref, dist = DEFAULT_REF, DEFAULT_DISTANCE
                else:
                    ref = m.group(1).upper()
                    try:
                        dist = float(m.group(2))
                    except ValueError:
                        dist = DEFAULT_DISTANCE

            rules[res_num] = (ATOM_GROUPS[group], ref, dist)

    return rules


def rescale_coordinates(pdb_in, rules, pdb_out, chain_id=None):
    if not os.path.exists(pdb_in):
        sys.exit(f"Error: PDB '{pdb_in}' not found.")

    # Collect: (res, atom) → [x,y,z]
    coords = {}
    with open(pdb_in, "r") as f:
        for line in f:
            if not line.startswith(("ATOM ", "HETATM")):
                continue
            try:
                res_num = int(line[22:26])
                atom = line[12:16].strip()
                line_chain = line[21].strip()
                if chain_id and line_chain != chain_id:
                    continue
                x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
                coords[(res_num, atom)] = [x, y, z]
            except:
                continue

    repositioned = 0
    for res_num, (atoms_to_move, ref_atom, target_dist) in rules.items():
        ref_key = (res_num, ref_atom)
        if ref_key not in coords:
            print(f"Warning: res {res_num} – reference atom '{ref_atom}' not found.")
            continue

        ref_coord = coords[ref_key]

        for atom_name in atoms_to_move:
            key = (res_num, atom_name)
            if key not in coords:
                continue  # atom doesn't exist → skip

            old_coord = coords[key]
            vec = [c - r for c, r in zip(old_coord, ref_coord)]
            old_dist = sum(v**2 for v in vec)**0.5
            if old_dist == 0:
                continue  # avoid division by zero

            # Unit vector in original direction
            direction = [v / old_dist for v in vec]

            # New position: ref + direction * target_dist
            new_coord = [r + d * target_dist for r, d in zip(ref_coord, direction)]
            coords[key] = new_coord
            repositioned += 1

    # Write output
    with open(pdb_in, "r") as fin, open(pdb_out, "w") as fout:
        for line in fin:
            if not line.startswith(("ATOM ", "HETATM")):
                fout.write(line)
                continue
            try:
                res_num = int(line[22:26])
                atom = line[12:16].strip()
                line_chain = line[21].strip()
                if chain_id and line_chain != chain_id:
                    fout.write(line)
                    continue
                key = (res_num, atom)
                if key in coords:
                    x, y, z = coords[key]
                    new_line = line[:30] + f"{x:8.3f}{y:8.3f}{z:8.3f}" + line[54:]
                    fout.write(new_line)
                else:
                    fout.write(line)
            except:
                fout.write(line)

    print(f"Repositioned {repositioned} atom(s) to fixed distance → '{pdb_out}'.")


def main():
    parser = argparse.ArgumentParser(description="Set distance of H1/H2 from reference atom to fixed value.")
    parser.add_argument("input_pdb", help="Input PDB")
    parser.add_argument("rescale_file", help="Rules: res group ref-dist or def")
    parser.add_argument("output_pdb", help="Output PDB")
    parser.add_argument("--chain", default=None)
    args = parser.parse_args()

    rules = parse_rescale_file(args.rescale_file)
    rescale_coordinates(args.input_pdb, rules, args.output_pdb, args.chain)


if __name__ == "__main__":
    main()

