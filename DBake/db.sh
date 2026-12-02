#!/bin/bash
python3 I.py input.gjf old.txt 3 4 5
python3 I.py output.gjf new.txt 3 4 5
python3 II.py -o old.txt -n new.txt -0 <val> -1 <val> -2 <val> -3 <val>
python3 III.py 5.pdb new.txt.DBed 6.pdb
python3 IV.py 4.pdb 6.pdb residues.txt 7.pdb
python3 V.py 3.pdb 7.pdb residues.txt 8.pdb
python3 VI.py 2.pdb 8.pdb residues.txt 9.pdb
python3 VII.py 1.pdb 9.pdb 10.pdb










