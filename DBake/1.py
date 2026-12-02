#!/usr/bin/env python3
"""
extract_residues.py

Extract all ATOM/HETATM lines belonging to the residue numbers listed in the
first column of residues.txt and write them to a new PDB file.

Command line:
    python extract_residues.py <input_pdb> <residues_file> <output_pdb> [--chain <chain_id>]

* residues_file – a text file where the first whitespace-separated column
  contains the residue numbers to be extracted.  Any additional columns are ignored.
"""

import argparse
import os
import sys


def read_residue_numbers(res_file: str) -> set:
    """
    Read residue numbers from the first column of a text file.
    Returns a set of integers.
    """
    if not os.path.exists(res_file):
        sys.exit(f"Error: residues file '{res_file}' not found.")

    residues = set()
    with open(res_file, "r") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue                     # skip empty lines and comments
            parts = line.split()
            if not parts:
                continue
            try:
                res_num = int(parts[0])
                residues.add(res_num)
            except ValueError:
                print(f"Warning: line {line_no} – cannot convert '{parts[0]}' to int, skipping.")
    if not residues:
        sys.exit("Error: no valid residue numbers found in residues file.")
    return residues


def extract_residues(pdb_in: str,
                     residues: set,
                     pdb_out: str,
                     chain_id: str | None = None) -> None:
    """
    Write all ATOM/HETATM lines whose residue number is in *residues* to *pdb_out*.
    If *chain_id* is given, only lines belonging to that chain are considered.
    """
    if not os.path.exists(pdb_in):
        sys.exit(f"Error: input PDB '{pdb_in}' not found.")

    written = 0
    with open(pdb_in, "r") as fin, open(pdb_out, "w") as fout:
        for line in fin:
            if not line.startswith(("ATOM ", "HETATM")):
                # preserve TER, END, HEADER, REMARK, etc.
                fout.write(line)
                continue

            try:
                line_chain = line[21].strip()
                res_num    = int(line[22:26].strip())
            except (ValueError, IndexError):
                # malformed line – copy anyway to keep file integrity
                fout.write(line)
                continue

            if chain_id is not None and line_chain != chain_id:
                continue

            if res_num in residues:
                fout.write(line)
                written += 1

    print(f"Extracted {written} atom records to '{pdb_out}'.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract ATOM/HETATM records for residues listed in the first column of a text file."
    )
    parser.add_argument("input_pdb", help="Input PDB file (e.g. sample2.txt)")
    parser.add_argument("residues_file", help="Text file with residue numbers in the first column")
    parser.add_argument("output_pdb", help="Output PDB file with selected residues")
    parser.add_argument("--chain", help="Optional chain ID to filter (e.g. 'A')", default=None)

    args = parser.parse_args()

    residues = read_residue_numbers(args.residues_file)
    extract_residues(args.input_pdb, residues, args.output_pdb, args.chain)


if __name__ == "__main__":
    main()

