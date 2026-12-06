import heapq
import struct
from collections import Counter
from itertools import count
from pathlib import Path
from PIL import Image

# Big-endian header: magic, version, width, height, symbol count, total payload bits
HEADER_FORMAT = ">4sBIIHQ"

class Node:
    # A node in the Huffman tree: leaves hold a symbol, internal nodes hold children
    def __init__(self, symbol=None, frequency=0, left=None, right=None):
        self.symbol = symbol
        self.frequency = frequency
        self.left = left
        self.right = right

def build_huffman_tree(frequencies):
    # Unique counter breaks frequency ties so the heap never compares Node objects
    tie_breaker = count()
    # Start with one leaf node per distinct symbol
    heap = [
        (frequency, next(tie_breaker), Node(symbol, frequency))
        for symbol, frequency in frequencies.items()
    ]
    heapq.heapify(heap)

    if not heap:
        raise ValueError("Cannot encode empty pixel data.")

    # Repeatedly merge the two least frequent nodes until one root remains
    while len(heap) > 1:
        frequency_a, _, node_a = heapq.heappop(heap)
        frequency_b, _, node_b = heapq.heappop(heap)
        parent = Node(frequency=frequency_a + frequency_b,
                      left=node_a, right=node_b)
        heapq.heappush(heap, (parent.frequency, next(tie_breaker), parent))

    return heap[0][2]


def get_code_lengths(root):
    # Maps each symbol to its code length (its depth in the tree)
    lengths = {}

    def visit(node, depth):
        # Leaf reached: record its depth as the code length
        if node.symbol is not None:
            # A one-symbol alphabet still needs one bit per pixel.
            lengths[node.symbol] = max(depth, 1)
            return
        visit(node.left, depth + 1)
        visit(node.right, depth + 1)

    visit(root, 0)
    return lengths


def build_canonical_codes(code_lengths):
    # Canonical Huffman: only lengths matter, codes are rebuilt in a fixed order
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
            raise ValueError("Invalid Huffman code lengths.")
        codes[symbol] = (code, length)
        # Next symbol gets the next consecutive code value
        code += 1
        previous_length = length

    return codes

def encode(image_path):
    image_path = Path(image_path)
    # Load the image and make sure it is 8-bit grayscale
    with Image.open(image_path) as image:
        if image.mode != "L":
            print("Converting image to grayscale...")
            image = image.convert("L")
        else:
            image.load()
        width, height = image.size
        # Flat byte sequence: one byte per pixel, row by row
        pixel_data = image.tobytes()

    # Sanity check: we must have exactly one byte per pixel
    if width <= 0 or height <= 0 or len(pixel_data) != width * height:
        raise ValueError("Pixel data size does not match image dimensions.")

    # Count how often each gray level appears
    actual_frequencies = Counter(pixel_data)

    # Build the tree, extract code lengths, then assign canonical codes
    tree = build_huffman_tree(actual_frequencies)
    code_lengths = get_code_lengths(tree)
    codes = build_canonical_codes(code_lengths)

    # Bit packing state: bytes written so far, the byte being filled,
    # how many bits it holds, and the total number of bits emitted
    encoded_data = bytearray()
    current_byte = 0
    bit_count = 0
    total_bits = 0

    # Write every pixel's code to the output, most significant bit first
    for symbol in pixel_data:
        code, length = codes[symbol]
        total_bits += length
        for shift in range(length - 1, -1, -1):
            current_byte = (current_byte << 1) | ((code >> shift) & 1)
            bit_count += 1
            # A full byte is ready: flush it and start a new one
            if bit_count == 8:
                encoded_data.append(current_byte)
                current_byte = 0
                bit_count = 0

    # Flush the last partial byte, padding the low bits with zeros
    if bit_count:
        encoded_data.append(current_byte << (8 - bit_count))

    # Output goes to <project>/data/output/<name>.huff
    output_path = Path(__file__).parent.parent / "data" / "output" / f"{image_path.stem}.huff"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("wb") as file:
        # File layout: header, code-length table, then the compressed bitstream
        file.write(struct.pack(
            HEADER_FORMAT, b"HUFF", 1, width, height,
            len(code_lengths), total_bits
        ))
        # Each entry stores a grayscale symbol and its canonical code length.
        for symbol, length in sorted(code_lengths.items()):
            file.write(struct.pack(">BB", symbol, length))
        file.write(encoded_data)

    project_root = Path(__file__).parent.parent
    print(f"Huffman file created: {output_path.relative_to(project_root)}")
    return output_path