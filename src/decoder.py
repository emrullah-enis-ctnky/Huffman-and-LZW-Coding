import struct
from pathlib import Path
from PIL import Image

# Big-endian header: magic, version, width, height, tree size in bytes, total payload bits
HEADER_FORMAT = ">4sBIIHQ"
VERSION = 2

class Node:
    # A node in the Huffman tree: leaves hold a symbol, internal nodes hold children
    def __init__(self, symbol=None, left=None, right=None):
        self.symbol = symbol
        self.left = left
        self.right = right

def deserialize_tree(data, position=0):
    # Read the tag byte at the current position
    tag = data[position]

    # Tag 1: leaf. The next byte is the gray level, so the node ends 2 bytes later.
    if tag == 1:
        return Node(symbol=data[position + 1]), position + 2

    # Tag 0: internal node. The left subtree comes first, then the right subtree.
    # Each call returns where it stopped reading, so the next one continues from there.
    if tag == 0:
        left, position = deserialize_tree(data, position + 1)
        right, position = deserialize_tree(data, position)
        return Node(left=left, right=right), position

    raise ValueError("Invalid node tag in Huffman tree.")


def decode(input_path):
    input_path = Path(input_path)
    with input_path.open("rb") as file:
        # Read and validate the fixed-size header
        header_size = struct.calcsize(HEADER_FORMAT)
        header = file.read(header_size)
        if len(header) != header_size:
            raise ValueError("Incomplete HUFF header.")

        magic, version, width, height, tree_size, total_bits = struct.unpack(
            HEADER_FORMAT, header
        )
        if magic != b"HUFF" or version != VERSION:
            raise ValueError("Unsupported HUFF file or version.")
        if width == 0 or height == 0 or tree_size == 0:
            raise ValueError("Invalid dimensions or tree size in HUFF header.")

        # Serialized tree
        tree_data = file.read(tree_size)
        if len(tree_data) != tree_size:
            raise ValueError("Incomplete Huffman tree.")

        # Everything after the tree is the compressed bitstream
        compressed_data = file.read()

    # The payload size must match the bit count in the header (rounded up to bytes)
    expected_bytes = (total_bits + 7) // 8
    if len(compressed_data) != expected_bytes:
        raise ValueError("Compressed data size does not match the header.")

    root, end = deserialize_tree(tree_data)
    if end != len(tree_data):
        raise ValueError("Unexpected extra bytes after the Huffman tree.")
    pixels = bytearray()
    pixel_count = width * height

    if root.symbol is not None:
        # One-symbol alphabet: the root is a leaf and every pixel is a single 0 bit
        for bit_index in range(total_bits):
            bit = (compressed_data[bit_index // 8] >> (7 - bit_index % 8)) & 1
            if bit != 0:
                raise ValueError("Invalid Huffman bit sequence.")
            pixels.append(root.symbol)
            if len(pixels) > pixel_count:
                raise ValueError("Decoded more pixels than the image dimensions allow.")
        node = root
    else:
        node = root
        # Read the bitstream one bit at a time, most significant bit first
        for bit_index in range(total_bits):
            byte_index = bit_index // 8
            bit_position = 7 - (bit_index % 8)
            bit = (compressed_data[byte_index] >> bit_position) & 1
            # Follow the branch: 0 = left, 1 = right
            node = node.right if bit else node.left
            # Leaf reached: emit the pixel and restart from the root for the next code
            if node.symbol is not None:
                pixels.append(node.symbol)
                if len(pixels) > pixel_count:
                    raise ValueError("Decoded more pixels than the image dimensions allow.")
                node = root

        # The stream must not stop in the middle of a code
        if node is not root:
            raise ValueError("Compressed data ends in the middle of a Huffman code.")

    # Integrity check on the decoded result
    if len(pixels) != pixel_count:
        raise ValueError("Decoded pixel count does not match image dimensions.")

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