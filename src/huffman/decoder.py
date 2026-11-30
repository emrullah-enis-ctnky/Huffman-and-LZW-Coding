import struct
from pathlib import Path
from PIL import Image

HEADER_FORMAT = ">4sBIIHQ"

# project folder (this file is in src/huffman, so go 3 folders up)
PROJECT_ROOT = Path(__file__).parent.parent.parent

def build_canonical_codes(code_lengths):
    ordered = sorted((length, symbol) for symbol, length in code_lengths.items())
    codes = {}
    code = 0
    previous_length = 0

    for length, symbol in ordered:
        code <<= length - previous_length
        if code >= (1 << length):
            raise ValueError("Invalid or oversubscribed Huffman code lengths.")
        codes[symbol] = (code, length)
        code += 1
        previous_length = length

    return codes


def build_decode_tree(codes):
    root = {}
    for symbol, (code, length) in codes.items():
        node = root
        for shift in range(length - 1, -1, -1):
            if "symbol" in node:
                raise ValueError("A Huffman code is a prefix of another code.")
            bit = (code >> shift) & 1
            node = node.setdefault(bit, {})
        if node or "symbol" in node:
            raise ValueError("Duplicate or conflicting Huffman code.")
        node["symbol"] = symbol
    return root


def decode(input_path):
    input_path = Path(input_path)
    with input_path.open("rb") as file:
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

        table_data = file.read(symbol_count * 2)
        if len(table_data) != symbol_count * 2:
            raise ValueError("Incomplete Huffman code-length table.")

        code_lengths = {}
        for index in range(symbol_count):
            symbol, length = struct.unpack_from(">BB", table_data, index * 2)
            if length == 0 or symbol in code_lengths:
                raise ValueError("Invalid or duplicate code-length entry.")
            code_lengths[symbol] = length

        compressed_data = file.read()

    expected_bytes = (total_bits + 7) // 8
    if len(compressed_data) != expected_bytes:
        raise ValueError("Compressed data size does not match the header.")

    codes = build_canonical_codes(code_lengths)
    root = build_decode_tree(codes)
    pixels = bytearray()
    node = root
    pixel_count = width * height

    for bit_index in range(total_bits):
        byte_index = bit_index // 8
        bit_position = 7 - (bit_index % 8)
        bit = (compressed_data[byte_index] >> bit_position) & 1
        if bit not in node:
            raise ValueError("Invalid Huffman bit sequence.")
        node = node[bit]
        if "symbol" in node:
            pixels.append(node["symbol"])
            if len(pixels) > pixel_count:
                raise ValueError("Decoded more pixels than the image dimensions allow.")
            node = root

    if node is not root:
        raise ValueError("Compressed data ends in the middle of a Huffman code.")
    if len(pixels) != pixel_count:
        raise ValueError("Decoded pixel count does not match image dimensions.")
    if total_bits != sum(code_lengths[symbol] for symbol in pixels):
        raise ValueError("Bit count does not match the decoded pixels.")

    if total_bits % 8 and compressed_data:
        unused_bits = 8 - (total_bits % 8)
        if compressed_data[-1] & ((1 << unused_bits) - 1):
            raise ValueError("Nonzero padding bits in compressed data.")

    image = Image.frombytes("L", (width, height), bytes(pixels))
    output_path = PROJECT_ROOT / "data" / "output" / f"{input_path.stem}.tiff"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, format="TIFF")
    print(f"Decoded image created: {output_path.relative_to(PROJECT_ROOT)}")
    return output_path
