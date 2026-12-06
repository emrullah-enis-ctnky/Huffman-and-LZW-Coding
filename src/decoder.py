import struct
from pathlib import Path
from PIL import Image

# Big-endian header: magic, version, width, height, symbol count, total payload bits
HEADER_FORMAT = ">4sBIIHQ"

def build_canonical_codes(code_lengths):
    # Rebuild the exact same canonical codes the encoder produced, from lengths only
    # (shorter codes first, ties broken by symbol value)
    ordered = sorted((length, symbol) for symbol, length in code_lengths.items())
    codes = {}
    code = 0
    previous_length = 0

    for length, symbol in ordered:
        # Moving to a longer length: shift the code left to append zero bits
        code <<= length - previous_length
        # The code must fit in `length` bits, otherwise the lengths are impossible
        if code >= (1 << length):
            raise ValueError("Invalid or oversubscribed Huffman code lengths.")
        codes[symbol] = (code, length)
        # Next symbol gets the next consecutive code value
        code += 1
        previous_length = length

    return codes


def build_decode_tree(codes):
    # Binary tree stored as nested dicts: keys 0/1 are branches, "symbol" marks a leaf
    root = {}
    for symbol, (code, length) in codes.items():
        node = root
        # Walk the code bit by bit from the most significant bit, creating nodes as needed
        for shift in range(length - 1, -1, -1):
            # Hitting a leaf mid-path means an earlier code is a prefix of this one
            if "symbol" in node:
                raise ValueError("A Huffman code is a prefix of another code.")
            bit = (code >> shift) & 1
            node = node.setdefault(bit, {})
        # The final node must be new and empty, otherwise two codes collide
        if node or "symbol" in node:
            raise ValueError("Duplicate or conflicting Huffman code.")
        node["symbol"] = symbol
    return root


def decode(input_path):
    input_path = Path(input_path)
    with input_path.open("rb") as file:
        # Read and validate the fixed-size header
        header_size = struct.calcsize(HEADER_FORMAT)
        header = file.read(header_size)
        if len(header) != header_size:
            raise ValueError("Incomplete HUFF header.")

        magic, version, width, height, symbol_count, total_bits = struct.unpack(
            HEADER_FORMAT, header
        )
        if magic != b"HUFF" or version != 1:
            raise ValueError("Unsupported HUFF file or version.")
        if width == 0 or height == 0 or symbol_count == 0 or symbol_count > 256:
            raise ValueError("Invalid dimensions or symbol count in HUFF header.")

        # Code-length table: one (symbol, length) byte pair per symbol
        table_data = file.read(symbol_count * 2)
        if len(table_data) != symbol_count * 2:
            raise ValueError("Incomplete Huffman code-length table.")

        code_lengths = {}
        for index in range(symbol_count):
            symbol, length = struct.unpack_from(">BB", table_data, index * 2)
            if length == 0 or symbol in code_lengths:
                raise ValueError("Invalid or duplicate code-length entry.")
            code_lengths[symbol] = length

        # Everything after the table is the compressed bitstream
        compressed_data = file.read()

    # The payload size must match the bit count in the header (rounded up to bytes)
    expected_bytes = (total_bits + 7) // 8
    if len(compressed_data) != expected_bytes:
        raise ValueError("Compressed data size does not match the header.")

    # Rebuild the codes and the lookup tree used for decoding
    codes = build_canonical_codes(code_lengths)
    root = build_decode_tree(codes)
    pixels = bytearray()
    node = root
    pixel_count = width * height

    # Read the bitstream one bit at a time, most significant bit first
    for bit_index in range(total_bits):
        byte_index = bit_index // 8
        bit_position = 7 - (bit_index % 8)
        bit = (compressed_data[byte_index] >> bit_position) & 1
        # Follow the branch; a missing branch means the data matches no valid code
        if bit not in node:
            raise ValueError("Invalid Huffman bit sequence.")
        node = node[bit]
        # Leaf reached: emit the pixel and restart from the root for the next code
        if "symbol" in node:
            pixels.append(node["symbol"])
            if len(pixels) > pixel_count:
                raise ValueError("Decoded more pixels than the image dimensions allow.")
            node = root

    # Integrity checks on the decoded result
    # The stream must not stop in the middle of a code
    if node is not root:
        raise ValueError("Compressed data ends in the middle of a Huffman code.")
    if len(pixels) != pixel_count:
        raise ValueError("Decoded pixel count does not match image dimensions.")
    # Re-add the code lengths of all decoded pixels; must equal the header's bit count
    if total_bits != sum(code_lengths[symbol] for symbol in pixels):
        raise ValueError("Bit count does not match the decoded pixels.")

    # Unused bits in the last byte are padding and must be zero (as the encoder writes them)
    if total_bits % 8 and compressed_data:
        unused_bits = 8 - (total_bits % 8)
        if compressed_data[-1] & ((1 << unused_bits) - 1):
            raise ValueError("Nonzero padding bits in compressed data.")

    # Rebuild the grayscale image from the raw pixel bytes
    image = Image.frombytes("L", (width, height), bytes(pixels))
    # Output goes to <project>/data/output/<name>.tiff
    output_path = Path(__file__).parent.parent / "data" / "output" / f"{input_path.stem}.tiff"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, format="TIFF")
    project_root = Path(__file__).parent.parent
    print(f"Decoded image created: {output_path.relative_to(project_root)}")
    return output_path