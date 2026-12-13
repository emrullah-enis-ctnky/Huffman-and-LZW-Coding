# Huffman and LZW Coding for Lossless Image Compression

From-scratch implementations and experimental evaluation of **Huffman coding** (Huffman, 1952) and **Lempel–Ziv–Welch (LZW) coding** (Welch, 1984) for 8-bit grayscale images, compared against first-order Shannon entropy and PNG.

**INF605 Fundamentals of Image Processing — Final Project (Group 8)**
- **Institution:** Turkish-German University, Fall 2026
- **Lecturer:** Dr. Batuhan Hangün
- **Topic:** Paper 8 — Huffman and LZW Coding

---

## Final Notebooks

1. **[`notebooks/huffman.ipynb`](notebooks/huffman.ipynb)** — Huffman coding for grayscale images
   - From-scratch binary Huffman tree construction, prefix-code generation, preorder tree serialization, MSB-first bit packing, and lossless decoding (same codec as `src/encoder.py` and `src/decoder.py`).
   - Self-contained `.huff` binary file format (23-byte big-endian header + serialized tree + packed bitstream).
   - Reproduction of Huffman (1952) Table II (13 messages, $L_{\text{avg}} = 3.42$).
   - Step-by-step walkthrough on `7.1.10.tiff`, evaluation across 10 USC-SIPI images + 2 synthetic images, compression ratio vs. $8/H$ curve, and image-size overhead analysis (`16x16` to `512x512`).

2. **[`notebooks/lzw.ipynb`](notebooks/lzw.ipynb)** — LZW encoder, decoder, bit packing, and experiments
   - From-scratch LZW encoder and decoder supporting both `"freeze"` and `"reset"` (`CLEAR` code) dictionary-full policies and the $KwKwK$ decoder special case.
   - Reproduction of Welch (1984) Figure 5 / Table 3 and Gonzalez & Woods (4th ed.) Example 8.7 (`90` bits vs. `128` raw bits, `1.42:1`).
   - Fixed-width and variable-width ($8 \to \texttt{max\_bits}$) MSB-first bit packing and self-contained `.lzw` (`LZW1`) binary file format (14-byte header + packed bitstream), verified bit-exact on disk.
   - Comparison against first-order Shannon entropy $H$, our Huffman encoder (`src/encoder.py`), and PNG across all 12 test images.
   - Parameter and paper experiments: `max_bits` sweep (`9`–`16`), `freeze` vs. `reset` with fixed vs. variable width (checking Welch's ~7% claim on 10,000-byte prefixes), and independent block-size study (Welch's Figure 3 in spirit).

---

## Key Results Summary

All 12 test images (10 USC-SIPI images + `stripes` and `noise` synthetic references) reconstruct **bit-for-bit identically** (`max |diff| = 0`) under both codecs.

- **Huffman coding** removes *coding redundancy* by coding pixels individually, staying within `0.035` bpp of first-order entropy $H$ before file overhead (and achieving `1.005:1`–`2.67:1` on real images, `7.97:1` on `stripes`, and `0.988:1` on uniform `noise`). Overhead from the header and serialized tree drops below 1% for images $\ge 256\times 256$.
- **LZW coding** exploits *spatial redundancy* by mapping repeating pixel sequences to dictionary codes:
  - On piecewise-constant / repetitive images, 12-bit LZW compresses far **below first-order entropy $H$** (`texmos3 flat mosaic`: `0.20 bpp` / `40.6:1` vs. $H = 2.98$; `stripes`: `0.22 bpp` / `36.2:1` vs. $H = 1.00$; `motion01 lake` with `reset`: `4.05 bpp` vs. $H = 6.14$).
  - On noisy natural photos and dense textures (`mandrill`, `texmos1`, `texmos3b`), raw-pixel 12-bit LZW often expands (`> 8 bpp`); using `CLEAR` resets with variable code width or larger dictionaries (`15`–`16` bits) improves smooth natural scenes (`1.14:1`–`2.07:1`), while Huffman remains more reliable on noisy textures.
  - **PNG** (2D scanline prediction + DEFLATE) achieves the lowest bpp across all test images.

---

## Repository Structure

```text
.
├── notebooks/
│   ├── huffman.ipynb              # Final Huffman coding notebook
│   ├── lzw.ipynb                  # Final LZW coding & comparison notebook
│   ├── background.ipynb           # Background / theory notes
│   └── week10_first_steps.ipynb   # Week 10 preliminary notebook
├── src/
│   ├── encoder.py                 # Standalone Huffman encoder (also imported by lzw.ipynb)
│   ├── decoder.py                 # Standalone Huffman decoder
│   ├── main.py                    # CLI single-image Huffman encode/decode/verify
│   └── test_all.py                # Batch lossless round-trip test over data/input/
├── data/
│   ├── input/                     # USC-SIPI test images (.tiff)
│   └── output/                    # Generated .huff, .lzw, and decoded .tiff files (gitignored)
├── docs/                          # Preliminary & Week 10 reports, presentation slides
├── figures/                       # Saved figures and CSV outputs
├── Research_Papers/               # Huffman (1952) and Welch (1984) papers
├── Teachers_Materials/            # Course project brief, Gonzalez & Woods Ch. 8, group sheet
├── requirements.txt
└── LICENSE
```

---

## Getting Started

Requires Python 3.10+.

```bash
git clone https://github.com/emrullah-enis-ctnky/Huffman-and-LZW-Coding.git
cd Huffman-and-LZW-Coding
pip install -r requirements.txt
```

### Run the final notebooks

```bash
jupyter notebook notebooks/huffman.ipynb
jupyter notebook notebooks/lzw.ipynb
```

Open either notebook and choose **Run All**. Each notebook takes under/about one minute. Input images are read from `data/input/`, and generated `.huff`, `.lzw`, and decoded `.tiff` files are written to `data/output/`.

### Run the standalone Huffman CLI scripts

```bash
python src/main.py 7.1.10.tiff   # Encode, decode, and verify a single image
python src/test_all.py           # Batch round-trip test on all images in data/input/
```

---

## Course Library Rule

All Huffman and LZW encoding, decoding, bit packing, and binary header serialization are implemented from scratch using Python built-ins and the standard library. `numpy`, `pandas`, `matplotlib`, `Pillow`, and `OpenCV` are used only for image I/O, array handling, tables, and plots. `cv2.imencode(".png", ...)` is used **only** as an external reference baseline for comparison.

---

## References

1. D. A. Huffman, "A Method for the Construction of Minimum-Redundancy Codes," *Proceedings of the IRE*, vol. 40, no. 9, pp. 1098–1101, 1952. [doi:10.1109/JRPROC.1952.273898](https://doi.org/10.1109/JRPROC.1952.273898)
2. T. A. Welch, "A Technique for High-Performance Data Compression," *IEEE Computer*, vol. 17, no. 6, pp. 8–19, 1984. [doi:10.1109/MC.1984.1659158](https://doi.org/10.1109/MC.1984.1659158)
3. R. C. Gonzalez and R. E. Woods, *Digital Image Processing*, 4th ed., Pearson, 2018, Chapter 8.
4. Test images: [USC-SIPI Image Database](https://sipi.usc.edu/database/) (used for research/educational purposes).

---

## Team (Group 8)

- **Ali Hamza Peçenek** — [@HamzaPecenek](https://github.com/HamzaPecenek)
- **Emre Akdeniz** — [@EmreAkdeniz42](https://github.com/EmreAkdeniz42)
- **Emrullah Enis Çetinkaya** — [@emrullah-enis-ctnky](https://github.com/emrullah-enis-ctnky)
- **Mehmet Emre Eminoğlu** — [@meeminoglu](https://github.com/meeminoglu)
- **Yunus Emre Arık** — [@Yunus-Emre-Arik](https://github.com/Yunus-Emre-Arik)

---

## License

This project is licensed under the [MIT License](LICENSE).
