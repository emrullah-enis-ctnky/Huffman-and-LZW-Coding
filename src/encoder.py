import heapq
from collections import Counter
from itertools import count

class Node():
    def __init__(self, char, freq):
        self.char = char
        self.freq = freq
        self.left = None
        self.right = None

unique_id = count() 

def build_huffman_tree(frequency):
    
    heap = [(freq, next(unique_id), Node(char, freq)) for char, freq in frequency.items()]

    heapq.heapify(heap)
    while len(heap) > 1:
        freq1, _, node1 = heapq.heappop(heap)
        freq2, _, node2 = heapq.heappop(heap)

        node = Node(None, freq1 + freq2)
        node.left = node1
        node.right = node2

        heapq.heappush(heap, (node.freq, next(unique_id), node))

    root_freq, _, root_node = heapq.heappop(heap)
    return root_node

def assign_values_to_frequencies(node):
    codes = {}

    def dfs(current_node, code, length):
        if current_node is None:
            return

        if current_node.char is not None:
            codes[current_node.char] = (code, length)
            return

        dfs(current_node.left, code * 2, length + 1)
        dfs(current_node.right, code * 2 + 1, length + 1)

    dfs(node, 0, 0)
    return codes


def encode(frekanslar, pixel_data, width, height,isim):
    ana_node = build_huffman_tree(frekanslar)
    new_dict = assign_values_to_frequencies(ana_node)

    # Huffman kodlarını bit dizisine dönüştür
    encoded_data = bytearray()
    current_byte = 0
    bit_count = 0
    total_bits = 0

    for pixel in pixel_data:
        code, length = new_dict[pixel]
        total_bits += length

        for shift in range(length - 1, -1, -1):
            bit = (code >> shift) & 1
            current_byte = (current_byte << 1) | bit
            bit_count += 1

            if bit_count == 8:
                encoded_data.append(current_byte)
                current_byte = 0
                bit_count = 0

    # Son byte'ı tamamla
    padding = 0
    if bit_count > 0:
        padding = 8 - bit_count
        current_byte <<= padding
        encoded_data.append(current_byte)

    # .huff dosyasını oluştur
    import struct
    from pathlib import Path

    output_path = Path("data/output/"+isim+".huff")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as file:

        # Header
        file.write(struct.pack(
            ">4sIIHQ",
            b"HUFF",
            width,
            height,
            len(new_dict),
            total_bits
        ))

        # Huffman kod tablosu
        for char, (code, length) in new_dict.items():
            file.write(struct.pack(">BH", char, length))

            byte_length = (length + 7) // 8
            code_bytes = code.to_bytes(byte_length, byteorder="big")
            file.write(code_bytes)

        # Padding bilgisi
        file.write(struct.pack(">B", padding))

        # Sıkıştırılmış veri
        file.write(encoded_data)

    print(f"Huffman dosyası oluşturuldu: {output_path}")
    print(f"Orijinal boyut: {len(pixel_data)} byte")
    print(f"Sıkıştırılmış boyut: {len(encoded_data)} byte")
    print(f"Padding: {padding} bit")

    return new_dict

    

