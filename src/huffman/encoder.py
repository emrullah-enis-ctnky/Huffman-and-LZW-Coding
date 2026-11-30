import heapq
import struct
from collections import Counter
from itertools import count
from pathlib import Path
from PIL import Image

HEADER_FORMAT = ">4sBIIHQ"

# project folder (this file is in src/huffman, so go 3 folders up)
PROJECT_ROOT = Path(__file__).parent.parent.parent

class Node:
    def __init__(self, symbol=None, frequency=0, left=None, right=None):
        self.symbol = symbol
        self.frequency = frequency
        self.left = left
        self.right = right

def build_huffman_tree(frequencies):
    tie_breaker = count()
    heap = [
        (frequency, next(tie_breaker), Node(symbol, frequency))
        for symbol, frequency in frequencies.items()
    ]
    heapq.heapify(heap)

    if not heap:
        raise ValueError("Cannot encode empty pixel data.")

    while len(heap) > 1:
        frequency_a, _, node_a = heapq.heappop(heap)
        frequency_b, _, node_b = heapq.heappop(heap)
        parent = Node(frequency=frequency_a + frequency_b,
                      left=node_a, right=node_b)
        heapq.heappush(heap, (parent.frequency, next(tie_breaker), parent))

    return heap[0][2]


def get_code_lengths(root):
    lengths = {}

    def visit(node, depth):
        if node.symbol is not None:
            # A one-symbol alphabet still needs one bit per pixel.
            lengths[node.symbol] = max(depth, 1)
            return
        visit(node.left, depth + 1)
        visit(node.right, depth + 1)

    visit(root, 0)
    return lengths


def build_canonical_codes(code_lengths):
    ordered = sorted((length, symbol) for symbol, length in code_lengths.items())
    codes = {}
    code = 0
    previous_length = 0

    for length, symbol in ordered:
        code <<= length - previous_length
        if code >= (1 << length):
            raise ValueError("Invalid Huffman code lengths.")
        codes[symbol] = (code, length)
        code += 1
        previous_length = length

    return codes

def encode(image_path):
    image_path = Path(image_path)
    with Image.open(image_path) as image:
        if image.mode != "L":
            print("Converting image to grayscale...")
            image = image.convert("L")
        else:
            image.load()
        width, height = image.size
        pixel_data = image.tobytes()

    if width <= 0 or height <= 0 or len(pixel_data) != width * height:
        raise ValueError("Pixel data size does not match image dimensions.")

    actual_frequencies = Counter(pixel_data)

    tree = build_huffman_tree(actual_frequencies)
    code_lengths = get_code_lengths(tree)
    codes = build_canonical_codes(code_lengths)

    encoded_data = bytearray()
    current_byte = 0
    bit_count = 0
    total_bits = 0

    for symbol in pixel_data:
        code, length = codes[symbol]
        total_bits += length
        for shift in range(length - 1, -1, -1):
            current_byte = (current_byte << 1) | ((code >> shift) & 1)
            bit_count += 1
            if bit_count == 8:
                encoded_data.append(current_byte)
                current_byte = 0
                bit_count = 0

    if bit_count:
        encoded_data.append(current_byte << (8 - bit_count))

    output_path = PROJECT_ROOT / "data" / "output" / f"{image_path.stem}.huff"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("wb") as file:
        file.write(struct.pack(
            HEADER_FORMAT, b"HUFF", 1, width, height,
            len(code_lengths), total_bits
        ))
        # Each entry stores a grayscale symbol and its canonical code length.
        for symbol, length in sorted(code_lengths.items()):
            file.write(struct.pack(">BB", symbol, length))
        file.write(encoded_data)

    print(f"Huffman file created: {output_path.relative_to(PROJECT_ROOT)}")
    return output_path
