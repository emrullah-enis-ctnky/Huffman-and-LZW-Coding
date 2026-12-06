import heapq
import struct
from collections import Counter
from itertools import count
from pathlib import Path
from PIL import Image

# Big-endian header: magic, version, width, height, tree size in bytes, total payload bits
HEADER_FORMAT = ">4sBIIHQ"
VERSION = 2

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


def build_codes(root):
    # Walk the tree: left edge = bit 0, right edge = bit 1.
    # Maps each symbol to (code value, code length).
    codes = {}

    # A one-symbol alphabet has a single leaf as root; it still needs one bit per pixel.
    if root.symbol is not None:
        codes[root.symbol] = (0, 1)
        return codes

    def visit(node, code, length):
        if node.symbol is not None:
            codes[node.symbol] = (code, length)
            return
        visit(node.left, code << 1, length + 1)
        visit(node.right, (code << 1) | 1, length + 1)

    visit(root, 0, 0)
    return codes


def serialize_tree(node):
    # Leaf: tag 1, then the gray level
    if node.symbol is not None:
        return bytes([1, node.symbol])
    # Internal node: tag 0, then the whole left subtree, then the whole right subtree
    return bytes([0]) + serialize_tree(node.left) + serialize_tree(node.right)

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
    frequencies = Counter(pixel_data)

    # Build the Huffman tree, derive the codes from it, and serialize the tree itself
    tree = build_huffman_tree(frequencies)
    codes = build_codes(tree)
    tree_bytes = serialize_tree(tree)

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
        # File layout: header, serialized Huffman tree, then the compressed bitstream
        file.write(struct.pack(
            HEADER_FORMAT, b"HUFF", VERSION, width, height,
            len(tree_bytes), total_bits
        ))
        file.write(tree_bytes)
        file.write(encoded_data)

    project_root = Path(__file__).parent.parent
    print(f"Huffman file created: {output_path.relative_to(project_root)}")
    return output_path