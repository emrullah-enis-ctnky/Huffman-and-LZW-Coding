import sys
from pathlib import Path
from PIL import Image
import encoder
import decoder

PROJECT_ROOT = Path(__file__).parent.parent
INPUT_DIR = PROJECT_ROOT / "data" / "input"
EXTENSIONS = {".tiff", ".tif", ".png", ".bmp", ".jpg", ".jpeg"}


def test_image(path):
    # Encode -> decode one image and return (original size, compressed size, reduction %)
    huff_path = encoder.encode(path)
    decoded_path = decoder.decode(huff_path)

    # Compare the decoded image with the original (encoder works on grayscale)
    with Image.open(path) as img:
        original = img.convert("L")
        original_size = original.size
        original_bytes = original.tobytes()
    with Image.open(decoded_path) as img:
        decoded_size = img.size
        decoded_bytes = img.tobytes()

    if original_size != decoded_size:
        raise ValueError(f"Size mismatch: original {original_size}, decoded {decoded_size}")
    if original_bytes != decoded_bytes:
        raise ValueError("Pixel data of the decoded image differs from the original")

    # Reduction is measured on file sizes: how much smaller the .huff file is
    source_bytes = path.stat().st_size
    huff_bytes = huff_path.stat().st_size
    return source_bytes, huff_bytes, (1 - huff_bytes / source_bytes) * 100


def main():
    files = sorted(p for p in INPUT_DIR.iterdir() if p.suffix.lower() in EXTENSIONS)
    if not files:
        print(f"No images found in {INPUT_DIR}")
        sys.exit(1)

    results = []   # (name, source bytes, huff bytes, reduction %)
    failures = []  # (name, error message)

    for path in files:
        try:
            source_bytes, huff_bytes, reduction = test_image(path)
            results.append((path.name, source_bytes, huff_bytes, reduction))
            print(f"[OK]   {path.name}: {source_bytes} -> {huff_bytes} bytes, reduction {reduction:.2f}%")
        except Exception as error:
            failures.append((path.name, f"{type(error).__name__}: {error}"))
            print(f"[FAIL] {path.name}: {error}")

    print("\n" + "=" * 50)
    if failures:
        print(f"{len(failures)} of {len(files)} images FAILED:")
        for name, message in failures:
            print(f"  - {name}: {message}")
        sys.exit(1)

    average = sum(r[3] for r in results) / len(results)
    total_source = sum(r[1] for r in results)
    total_huff = sum(r[2] for r in results)
    total_reduction = (1 - total_huff / total_source) * 100

    print(f"All {len(files)} images passed.")
    print(f"Average reduction (mean of per-image rates): {average:.2f}%")
    print(f"Overall reduction (total bytes {total_source} -> {total_huff}): {total_reduction:.2f}%")


if __name__ == "__main__":
    main()