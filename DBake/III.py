import sys

def read_text_coordinates(text_file):
    """Read x, y, z coordinates from the text file and return a list."""
    coords = []
    with open(text_file, 'r') as f:
        for line in f:
            # Skip empty or comment lines
            if line.strip() and not line.startswith('#'):
                # Assuming text file format: x y z (space-separated)
                try:
                    x, y, z = map(float, line.strip().split())
                    coords.append((x, y, z))
                except ValueError:
                    print(f"Warning: Skipping malformed line: {line.strip()}")
    return coords

def update_pdb_coordinates(pdb_file, coords, output_pdb):
    """Update coordinates in the PDB file using the provided list of coordinates."""
    updated_lines = []
    coord_index = 0  # Track the current coordinate set

    with open(pdb_file, 'r') as f:
        for line in f:
            if line.startswith(('ATOM', 'HETATM')):
                if coord_index >= len(coords):
                    print(f"Error: Not enough coordinates in text file for atom at line: {line.strip()}")
                    sys.exit(1)
                # Get the new coordinates
                x, y, z = coords[coord_index]
                # Format coordinates into PDB format (fixed-width fields)
                new_line = (
                    f"{line[:30]}"  # Everything before x-coordinate
                    f"{x:8.3f}{y:8.3f}{z:8.3f}"  # New coordinates
                    f"{line[54:]}"  # Everything after z-coordinate
                )
                updated_lines.append(new_line)
                coord_index += 1
            else:
                updated_lines.append(line)  # Non-ATOM/HETATM lines are unchanged

    if coord_index < len(coords):
        print(f"Warning: Text file contains {len(coords) - coord_index} extra coordinates not used.")

    # Write the updated PDB file
    with open(output_pdb, 'w') as f:
        f.writelines(updated_lines)

def main():
    if len(sys.argv) != 4:
        print("Usage: python update_pdb.py input.pdb coords.txt output.pdb")
        sys.exit(1)

    pdb_file = sys.argv[1]
    text_file = sys.argv[2]
    output_pdb = sys.argv[3]

    # Read coordinates from text file
    coords = read_text_coordinates(text_file)
    print(f"Read {len(coords)} coordinates from {text_file}")

    # Update PDB file
    update_pdb_coordinates(pdb_file, coords, output_pdb)
    print(f"Updated PDB file written to {output_pdb}")

if __name__ == "__main__":
    main()
