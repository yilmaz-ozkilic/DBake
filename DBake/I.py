import sys
import re

def is_number(string):
    """Check if a string can be converted to a float."""
    try:
        float(string)
        return True
    except ValueError:
        return False

def extract_columns(input_file, output_file, col1, col2, col3):
    """Extract specified columns from a text file and write to output file."""
    # Convert column indices to 0-based
    col_indices = [int(col1) - 1, int(col2) - 1, int(col3) - 1]
    
    # Read the input file
    with open(input_file, 'r') as f:
        lines = f.readlines()
    
    # Variables to track data block
    in_data_block = False
    extracted_data = []
    
    for line in lines:
        # Strip whitespace and split the line
        tokens = line.strip().split()
        
        if not in_data_block:
            # Check for line with exactly two numbers
            if len(tokens) == 2 and all(is_number(token) for token in tokens):
                in_data_block = True
            continue
        
        # Check for empty line to end data block
        if not tokens:
            break
        
        # Extract numbers from the specified columns
        if all(len(tokens) > col for col in col_indices):
            selected_cols = [tokens[col] for col in col_indices if is_number(tokens[col])]
            if len(selected_cols) == len(col_indices):
                extracted_data.append(selected_cols)
    
    # Write extracted data to output file
    with open(output_file, 'w') as f:
        for row in extracted_data:
            f.write(' '.join(row) + '\n')

def main():
    # Check for correct number of command-line arguments
    if len(sys.argv) != 6:
        print("Usage: python script.py input_file output_file col1 col2 col3")
        sys.exit(1)
    
    # Get arguments
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    col1, col2, col3 = sys.argv[3], sys.argv[4], sys.argv[5]
    
    # Validate column indices
    try:
        col1, col2, col3 = int(col1), int(col2), int(col3)
        if not all(col > 0 for col in [col1, col2, col3]):
            raise ValueError("Column indices must be positive integers.")
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
    
    # Extract columns
    try:
        extract_columns(input_file, output_file, col1, col2, col3)
        print(f"Data extracted successfully to {output_file}")
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

