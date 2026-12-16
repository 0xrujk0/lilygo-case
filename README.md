# LILYGO Screen‑4.7‑S3 V2.4 case (P10)

A parametric, 3D-printable case for the **LILYGO T5 4.7" e‑paper Screen‑4.7‑S3 V2.4 (Basic)** with a replaceable Ø 19 × 70 mm cell. It holds the board behind the display window, exposes USB‑C, microSD and the RST / BOOT / IO21 buttons, and has a sliding lid for swapping the cell without opening the case.

- **Outer size:** 131.20 × 72.17 × 36.45 mm
- **Fasteners:** 4× M3 × 12 mm, 10× ST 2 × 6 mm
- **Print:** 14 parts, 0.4 mm nozzle, 0.16 mm layers, PLA or PETG, about 4.5 h for the case and test print on a Bambu Lab P1S
- **Status:** design verified in software only (volume interference and motion checks, STEP re-import). A physical print and fit test on a real board has not been done yet.

## Quick start

| I want to… | Use |
|---|---|
| Print it on a Bambu P1S | [`export/LILYGO-P10-Bambu-P1S-0.4.3mf`](export/LILYGO-P10-Bambu-P1S-0.4.3mf), a Bambu Studio project (plate 1: test print, plate 2: case) |
| Print on another printer | [`export/STL`](export/STL), every part in print orientation, in mm |
| Check the contacts first | [`export/test-print`](export/test-print), a small coupon with both contact seats and one key guide |
| Assemble it | [Assembly guide (PDF)](docs/P10-Assembly-Guide-EN.pdf) and [illustrations](docs/MakerWorld-EN) |
| Open it in CAD | [STEP assembly](export/LILYGO-Screen-4.7-S3-V2.4-Basic-P10.step) |
| Read the design details | [docs/design-notes.md](docs/design-notes.md) |
| Edit the model | [`case.py`](case.py) (build123d) |

## Rebuild from source

Python 3.12 is required, because build123d 0.13 does not support newer versions yet.

```sh
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python case.py --check --views --out build
```

`--check` runs the interference and motion checks (about a minute). `--views` renders the PNG views with `views.py`. Dimensions and clearances are at the top of `case.py`.

## Repository layout

```
case.py        parametric model, checks and export (build123d)
views.py         renders the preview images (Pillow, numpy)
export/            STL, STEP, Bambu Studio projects, views and check reports
docs/              assembly guide, MakerWorld images, design notes
```

## Sources

The board outline and footprints come from the manufacturer's repository at commit `50224221fb81a8fcf9068532374b775af84a38d4` of [Xinyuan-LilyGO/LilyGo-EPD47](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/tree/50224221fb81a8fcf9068532374b775af84a38d4): [shell DXF](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/tree/esp32s3/shell) · [V2.4 schematic](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/blob/esp32s3/schematic/Screen-4.7-S3-V2.4%2024-12-03.pdf) · [ED047TC1 panel datasheet](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/blob/esp32s3/datasheet/ED047TC1.pdf).

Battery contact dimensions, the 0.22 mm key rest gap and the spring travel are trial values. Confirm them with the test print before committing to a full print.

## License

Copyright © 2026 0xrujk0

This project (model, code, documentation and images) is licensed under [Creative Commons Attribution‑ShareAlike 4.0 International](LICENSE) (CC BY‑SA 4.0). You may share and modify it, including commercially, if you credit the author and release your changes under the same license.

LILYGO® is a trademark of its owner. This project is not affiliated with or endorsed by LILYGO.
