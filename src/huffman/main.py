import sys
from pathlib import Path
from PIL import Image
import decoder
import encoder

# project folder (this file is in src/huffman, so go 3 folders up)
PROJECT_ROOT = Path(__file__).parent.parent.parent
file_path = PROJECT_ROOT / "data" / "input"

def main():
    arguments = sys.argv[1:]
    file_name = arguments[0] if len(arguments) > 0 else "1.1.01.tiff"
    input_file = file_path / file_name
    if not input_file.exists():
        relative_input = input_file.relative_to(file_path.parent)
        print(f"File not found: {relative_input}")
        return
    
    input_file_size = input_file.stat().st_size

    print(f"Source image file size: {input_file_size} bytes")
    huff_file = encoder.encode(input_file)

    output_file_size = huff_file.stat().st_size

    print(f"Compressed file size: {output_file_size} bytes")

    created_output_file = decoder.decode(huff_file)

    print(f"Decoded image file size: {created_output_file.stat().st_size} bytes")

    # round-trip check: the decoded image must be exactly the same as the original
    original = Image.open(input_file).convert("L")
    decoded = Image.open(created_output_file)

    if original.size == decoded.size and original.tobytes() == decoded.tobytes():
        print("Round-trip OK: decoded image is identical to the original")
    else:
        print("Round-trip FAILED: decoded image is different!")

if __name__ == "__main__":
    main()
