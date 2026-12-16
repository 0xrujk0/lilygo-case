# LILYGO Screen‑4.7‑S3 V2.4 Basic · P10 design notes

The case, including the three buttons, measures **131.20 × 72.17 × 36.45 mm**. A **Ø 19 × 70 mm** cell is inserted from the rear under a sliding lid. The recessed well rests on the rear cover. The black 15 mm GPIO header can stay fitted.

| File | Use |
|---|---|
| [English assembly guide (PDF, 5 A4 pages)](P10-Assembly-Guide-EN.pdf) · [12 standalone images](MakerWorld-EN) | Plate fitting, wiring, board and key placement, screw map and cell replacement. |
| [Bambu Studio project for P1S](../export/LILYGO-P10-Bambu-P1S-0.4-PETG.3mf) | Two pre-sliced plates, with all editable objects, profiles, orientations and supports. |
| [Standalone front frame for P1S](../export/LILYGO-P10-Frame-Bambu-P1S-0.4-PETG.3mf) | Can be printed on its own, for example to test the window. About 51 min and 18.45 g of PETG. |
| [STEP assembly](../export/LILYGO-Screen-4.7-S3-V2.4-Basic-P10.step) | Closed case for FreeCAD. Separate groups for printed parts, board, battery with contacts, and screws. |
| [build123d source](../case.py) · [views source](../views.py) | Editable dimensions, the model, motion checks and a fresh export. |
| [14 printed parts](../export/STL) · [5 test-print files](../export/test-print) | Every STL is in mm and in its print orientation. |
| [Front](../export/views/01-front.png) · [Rear with open lid](../export/views/02-rear.png) · [Sections through the cell](../export/views/03-section.png) | Views generated from the same CAD assembly. |
| [Well placement above the PCB](../export/views/04-placement.png) · [Closed lid and empty well](../export/views/05-rear-cover.png) | Cell position relative to the PDF and access to the contacts. |

## Board seating

PCB_LIFT = 1.00 mm raises the board supports toward the rear cover. With the frame lying face down, the seated laminate surface is 6.05 mm above the face. The distance from the face to the frame/back joint stays 12.05 mm. The case depth is 36.45 mm, which keeps the clearances around the cell, the JST connector and the components under the well.

Before inserting the board, remove all four clips, the keys and the upper guide. Align USB‑C with its opening and lower the board straight down, holding it by the laminate. New chamfers on the short edges and on the tops of the side stops guide it onto the four supports. The total longitudinal play for a 118.40 mm board is 0.45 mm. Separate clips then retain the board.

## Battery plate cut-outs

Both tabs, the side entries and both Ø 2.60 mm bores point to the long edge with the buttons. The bore centres are 33.20 and 119.90 mm from the short USB edge of the PCB and 17.86 mm from the button edge. A groove on the underside joins both leads and routes the wire pair out at the USB end. The floor under the cell separates them from the battery.

At each end of the inner well there is a seat open from above. A U-shaped opening **5.80 mm** wide continues through the clip. The plate rests on the bottom stop and leans on two rear faces when the cell pushes on it. The clip catches the two top corners. Nominal clearance is 0.04 mm between the rear stop and the plate, and 0.12 mm at the front guide edges. [Detail of both seats, insertion and section](../export/views/06-contact-seats.png)

| Feature | Dimension in the model |
|---|---|
| Space for the 12 mm wide base edge | 12.70 mm |
| Guide groove at each plate edge | 1.10 mm for an assumed 0.40 mm plate |
| Vertical groove for the bent ears | 2.90 mm in the bottom stop |
| Side groove for the solder tab | 1.50 mm where it passes the guide, with a widened wire pocket |
| Height of the widened entry above the guide | 1.70 mm |

The spring contact goes at the USB end. Remove the removable supports from the bottom groove. Thread the wires from below upward, each through its own bore. Slide the plates in from above through the cell opening, with the bulge toward the cell and the tabs toward the buttons. On plate 1 both new seats are in the test base.

## Dimensions from the PDF and the board

Viewed from the rear, USB is on the left and the buttons are at the top. The origin is where the extended straight edges of the laminate meet. **x** is measured from the short USB edge to the right, **d** from the long button edge inward. In the model Y = −d. Heights Z are measured from the seated PCB surface toward the rear cover. The manufacturer's check template is rotated by 180° relative to this view. The 50 mm check line must measure 50 mm when printed at 100 %.

The back of the board is marked Screen‑4.7‑S3 V2.4 dated 3 Dec 2024. Both reference sheets describe the non-touch version. The manufacturer keeps separate panel variants in the shell folder. The outline and footprints were checked on the esp32s3 branch, commit 50224221fb81a8fcf9068532374b775af84a38d4. The V2.4 schematic confirms S5 on reset, S6 on IO0 and S4 on IO21. The DXF drawing does not give the seating height of a specific board. [Manufacturer shells and variants](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/blob/esp32s3/shell/README.MD) · [Official DXF](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/blob/esp32s3/shell/EPD47-S3.dxf) · [V2.4 schematic](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/blob/esp32s3/schematic/Screen-4.7-S3-V2.4%2024-12-03.pdf)

| Feature | Dimension in P10 and its source |
|---|---|
| PCB | Reference envelope **118.12 × 63.12 mm** from the KeepOutLayer. The shape includes the cut-out on the opposite long edge. The stops were tested in the model with the owner's measured length **118.40 mm** as well. |
| Buttons | Axis from the USB edge: **RST 30.89 mm, BOOT 40.20 mm, IO21 48.56 mm**. Spacings are 9.31 and 8.36 mm. They are pressed parallel to the PCB, inward from the long edge. |
| USB‑C | Axis **d = 23.79 mm**, DXF metal outline **8.64 mm** wide. The model uses the owner's 2 mm protrusion and room for a 9 mm metal height. The wall opening is **14.70 × 13.05 mm** for a connector body up to 13.4 × 9.0 mm at two checked axis heights. |
| microSD | Centre x = 60 mm and slot width 15 mm from the owner's measurements. The opening was also verified for card and finger travel across the whole interval up to x = 61.65 mm, where the footprint reference point lies. Reference card protrusions from the PCB edge are +0.40 mm latched, −0.70 mm pushed in and +3.80 mm ejected. |
| Display | LONG_EDGE_INSET = 1.00 mm moves each long rim inward. The cut-out is nominally **102.88 × 58.52 mm**, **102.91 × 58.55 mm** at the end of the chamfer in the finished STL. With the nominal centring there is a 0.10 mm margin between each long opening edge and the image, top and bottom. The actual image position on your unit can be checked by measuring it. The gap perpendicular under the front rim to the glass is 1.65 mm. [ED047TC1 panel drawing](https://github.com/Xinyuan-LilyGO/LilyGo-EPD47/blob/esp32s3/datasheet/ED047TC1.pdf) |
| Mounting | The four frame screws lie outside the PCB outline. Four supports on the short edges rest on strips of bare laminate 1.10 × 5.00 mm. Their centres are 5.50 mm from the long edges. The board hole coordinates from the photo are for display only. |

## Battery well

The battery sheet proposes the area **x = 43 to 115 mm, d = 20 to 40 mm**, from the Basic V2.3 photo. The lowest outer face of the printed well has exactly this 72 × 20 mm footprint. The cell centre is **x = 79, d = 30 mm**. Your cell occupies x = 44 to 114 mm and d = 20.50 to 39.50 mm. That leaves 1.00 mm at each end and 0.50 mm at each side relative to the footprint edge. The paper outline 65 × Ø 18 mm was a reference. [P10 plan view](../export/views/04-placement.png)

With both plates in their working position the cell needs **77.90 mm** between the outer faces of the plates. That is why the seats are higher above the PCB. The spring negative is on the USB side, the fixed positive at the opposite end. The well body itself is **91.40 mm** long and **30.90 mm** wide. With the mounting ears it is **41.40 mm** wide. The 79 mm from your measurement is a separate figure for the free length.

| Section from the seated PCB surface | Z in the model |
|---|---:|
| Top of low components in the marked area / bottom of the well / vertical gap | 3.25 / 4.50 / **1.25 mm** |
| Bottom of the raised parts outside the lowest surface | 5.75 mm |
| Top of the plugged white connector with the wire bend / bottom of the local recess / vertical gap | 7.40 / 8.50 / **1.10 mm** |
| Lowest point of the seated cell | 8.15 mm |
| Top of the black GPIO / vertical gap to the inside of the rear cover | 15.00 / 12.60 mm |

The heights 3.25 and 7.40 mm and the component outlines are design values. Both PDFs confirm the planar dimensions of the board and controls. The height fields under the well were left empty on the battery sheet. The smallest **spatial** gap to the modelled white connector is 0.85 mm at the side and 6.36 mm to the GPIO. The fixed divider is 2.00 mm thick, 1.52 mm under the blind ribbon groove. From the outer plane of the back to the inner floor of the well is 23.90 mm. [Longitudinal and cross section](../export/views/03-section.png)

The contacts have measured bases of **11 × 12 mm**. The total thickness of the free fixed contact is **1.50 mm** and of the spring contact **11.00 mm**. The model assumes a 0.40 mm plate, a side solder tab of 2.90 × 6.80 mm and an ear bend of 0.70 mm. The whole spring contact measures 6.40 mm with the cell seated, 5.60 mm during insertion, and a lower working limit of 4.40 mm. These three trial values can be tuned after printing against the real spring.

## Printing and the test print

**On a P1S, open the 3MF in Bambu Studio as a project.** It is set for a 0.4 mm nozzle, a Textured PEI Plate and one spool of Generic PETG. In the preview you can select one plate and use *Print plate*. After changing the filament or profile, use *Slice plate*. [P1S project](../export/LILYGO-P10-Bambu-P1S-0.4-PETG.3mf)

| Plate | Parts | Time per Bambu Studio | PETG |
|---|---|---:|---:|
| 01 – Test print | Base, bridge, RST and both contact clips. | 43 min | 7.9 g |
| 02 – P10 case | Frame, back, lid, well, guide, three keys, four PCB clips and both contact clips. | 4 h 03 min | 100.45 g |

The project uses a **0.16 mm** layer, a **0.20 mm** first layer, three Arachne walls, five top and four bottom layers and **20 % Gyroid infill**. The Generic PETG profile sets **255 °C nozzle and 70 °C bed**. Speeds come from the system process 0.16mm Optimal for the P1S: 200 mm/s for outer walls, 300 mm/s for inner walls, 330 mm/s for sparse infill and 50 mm/s for first-layer outlines. The Generic PETG profile limits volumetric flow to 12 mm³/s. The speed reached on short paths also depends on acceleration and cooling. Supports of the same PETG sit under small overhangs of the frame, on the back, the well and the keys. The frame, well, keys and PCB clips have an outer brim. All objects are stored in their original print orientation. Both plates were reloaded from the final 3MF and sliced in Bambu Studio 2.9.1.70. [Process 0.16mm Optimal in the Bambu Studio sources](https://github.com/bambulab/BambuStudio/blob/master/resources/profiles/BBL/process/0.16mm%20Optimal%20%40BBL%20X1C.json) · [Generic PETG material](https://github.com/bambulab/BambuStudio/blob/master/resources/profiles/BBL/filament/Generic%20PETG%20%40base.json)

For the contact test, print plate 1 on its own. The base is about **36 × 37.7 × 19.03 mm**. Add the bridge, the RST key and the + and − clips. Assembly needs six ST 2 × 6 mm screws, which you can reuse on the case afterwards. Insert both plates with their raised ears, fit the clips and try pressing and release. The marks next to the negative contact show the free, seated and insertion positions of the spring. The longest mark shows the position with the cell. On the test mandrel of the key, check the 0.22 mm rest clearance and the travel of 0.46 mm to the stop. Electrical switching is tested with the board. [Coupon files](../export/test-print)

The STL files are oriented for **PETG, a 0.4 mm nozzle and a 0.16 mm layer**. Use three perimeters for walls. Clean burrs from guides and grooves after printing.

| Part | Orientation and supports |
|---|---|
| Front frame | Visible face down. Locally support the roof of the USB opening and, depending on the printer, the small PCB supports. |
| Back | Flat outer face down. Add local supports in the slicer under the rail overhangs and the latch recesses. |
| Inner well | Lowest floor face down, opening up. Support the raised ends, the bump above the plug and the mounting ears. |
| Lid | Flat inner face down. The flexible tongue lies in the layer plane. |
| Three keys | Spring-arm face down. Small supports under the nose and collar can be removed before assembly. |
| Upper guide and test bridge | Flat outer face down, cavities up. |
| Board clips, contact clips and coupon | Wide flat face down. |

## Assembly and use

- **4× M3 × 12 mm**, length under the head. For a flat-bottomed head up to Ø 5.8 × 3 mm the cover has a Ø 6.40 mm opening. The shank passes through a Ø 3.35 mm hole. Before fitting the electronics, cut an M3 × 0.5 thread into the four blind Ø 2.50 mm holes in the front frame. Nominal engagement 4.36 mm, reserve under the tip 1.07 mm.
- **10× ST 2 × 6 mm** self-tapping into plastic. Four hold the well, four hold the two contact clips and two hold the key guide. The head model is Ø 3.75 × 1.50 mm with a Ø 1.65 mm pilot hole. Lengths are under the head.
- Two insulated wires up to 1.4 mm in diameter and about 60 mm of soft ribbon 8 mm wide and about 0.30 mm thick.

1. Remove the supports from the bottom groove of the well. First thread the wires from below upward through the bores. Connect them to the contacts away from the board. Insert the plates from above into their separate seats, point the tabs into the side pockets and screw on the marked clips. Each wire has its own bore into the groove on the underside of the well. The wire pair leaves at the USB end and runs to the white connector.
2. From the inside, place the well against the rear cover and secure it from behind with four small screws. Lay the ribbon across the groove under the cell.
3. Place the PCB in the front frame on the exposed laminate strips. Insert the four clips and check both flex bends. The clips leave 0.16 mm clearance above the laminate. The wider end of the frame belongs to USB‑C. Check that the image edge is not covered. The four supports on the short edges rest on exposed laminate. After tightening, the plastic posts carry the load. Put each key in its own guide, seat the anchors of the spring arms and fit the upper guide. After connecting the battery lead, close the back, secure the guide with two small screws and tighten the frame until it seats.
4. To replace the cell, press the side tongue of the latch through the recess and slide the lid **toward USB**. After 83.80 mm it latches in the open position. A second press lets it come off completely. Insert the negative end first against the spring at USB and lower the positive end onto the seats. To remove, lift the positive end first by the ribbon. The main case stays closed.

## Verification and re-export

The check compares solid volumes in the closed assembly with an intersection threshold of 0.00001 mm³. It covers the three keys to the mechanical stop and RST and BOOT held at the same time, unlocking and the whole straight lid path, plate insertion and 69 cell insertion positions with tilting from 21°. USB is tested with both the metal and the plastic part of the cable. For microSD, the straight card path, the push-in and access with two grip gauges are tested. The STEP file passed a re-import through OpenCascade. The local FreeCAD stopped at startup because of a Qt library. These are software checks. The real spring force, glass position, seating heights and the click of the fitted microswitches will be confirmed by assembly. [Slicer path check](../export/checks-slicer.txt) · [Motion check results](../export/checks.txt) · [Printability and STEP import](../export/checks-fdm.txt)

Dimensions and clearances are at the start of the file. ZONE_X0, ZONE_X1, ZONE_D0 and ZONE_D1 set the position of the lowest floor. CELL_LENGTH and CELL_DIAMETER set the cell size. PLUS_BASE_*, MINUS_BASE_* and *_TOTAL_* set the contacts including their working compression. Guide grooves are the thickness of the specific plate plus twice CONTACT_SLOT_CLEARANCE. CONTACT_EDGE_CLEARANCE sets the side clearance of the base. CONTACT_WINDOW_WIDTH sets the width of the U opening, and TAB_FACE_CLEARANCE and TAB_EDGE_CLEARANCE set the free space around the solder tab. BUTTON_REST_GAP sets the gap in front of the microswitch and BUTTON_GUIDE_CLEARANCE the clearance in the guide. The lid has LID_SIDE_CLEARANCE = 0.25 mm per side and LID_HEIGHT_CLEARANCE = 0.22 mm. Running the script with `--check` recomputes the collisions after any edit.

With Python 3.12, run the following in the source folder. Output goes to the `export` folder next to it; use `--out` for a different folder.

```sh
python -m pip install -r requirements.txt
python case.py --check --views
```
