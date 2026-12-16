<h1 align="center">LILYGO Screen‑4.7‑S3 case</h1>

<p align="center">
  <b>A parametric, 3D-printable enclosure for the LILYGO T5 4.7" e‑paper board,<br>
  with a battery you can swap without opening the case.</b>
</p>

<p align="center">
  <img src="docs/MakerWorld-EN/01-front-view.png" alt="Front view of the P10 enclosure" width="720">
</p>

<p align="center">
  <img alt="License: CC BY-SA 4.0" src="https://img.shields.io/badge/license-CC%20BY--SA%204.0-lightgrey">
  <img alt="Made with build123d" src="https://img.shields.io/badge/CAD-build123d-0d7c80">
  <img alt="Printer: Bambu Lab P1S" src="https://img.shields.io/badge/printer-Bambu%20Lab%20P1S-2ea44f">
</p>

Your e‑paper display deserves better than a bare PCB. This case holds the **Screen‑4.7‑S3 V2.4 (Basic)** board behind a precisely cut window, keeps USB‑C, microSD and the **RST / BOOT / IO21** buttons within reach, and fits a replaceable **Ø 19 × 70 mm** cell under a sliding lid.

## Highlights

- **Compact:** 131.20 × 72.17 × 36.45 mm including the button plungers.
- **Swappable battery:** a latching sliding lid at the back, with the metal contact plates held in printed seats.
- **Fully parametric:** change the cell size, clearances or window in one Python file and re-run the checks.
- **Checked, not guessed:** about 7,800 volume interference and motion checks cover buttons, lid, cell insertion, USB and microSD access.
- **Printable at home:** 14 parts, 0.4 mm nozzle, 0.16 mm layers, PLA or PETG, about 4 h on a Bambu Lab P1S. A small test plate checks the contact fit first.
- **Simple hardware:** 4× M3 × 12 mm and 10× ST 2 × 6 mm screws.
- **Well documented:** an illustrated assembly guide, labelled images and design notes.

<p align="center">
  <img src="docs/MakerWorld-EN/03-exploded-assembly.png" alt="Exploded assembly" width="640">
</p>

> **Status:** verified in software only (interference and motion checks, STEP re-import). A physical print and fit test on a real board has not been done yet. Print the test plate first.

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
