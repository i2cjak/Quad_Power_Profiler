# Enclosure

Two parts milled from 6061-T6, bead blasted, anodized dark charcoal, legend engraved by laser. Outside 248 × 142.5 × 27.7 mm, 30.2 mm high on its feet. Shell 471 g, base 322 g.

All models use one coordinate system: X to the right along the front, Y to the rear, Z up. The board occupies X 0…238, Y 0…135, Z 0…1.6 mm. The board file on disk has its page corner at (30, 165), which becomes (0, 0) here.

## Files

| File | What it is |
|---|---|
| `enclosure_shell.sc`, `.step`, `.fab.json` | Shell: top, four walls, all openings, bosses |
| `enclosure_base.sc`, `.step`, `.fab.json` | Base plate with countersinks and foot recesses |
| `enclosure_legend.sc`, `enclosure_legend_{top,front,rear,bottom}.dxf` | Laser engraving, four faces |
| `enclosure_hardware.sc`, `.step` | Standoffs, screws, feet, light pipes and gap pads in place |
| `enclosure_assembly.sc` | Shell, base, hardware and board put together |
| `hardware.csv` | Case hardware to buy, apart from the electronics parts |
| `banana_jack_4mm.sc`, `tact_switch.sc`, `usb_c_receptacle.sc` | Models of parts for the board's 3D view |
| `checks/` | Fit check and its last result |

## Shell

- Walls: front and rear 3 mm, sides 4 mm, top 3 mm. 1.5 mm bevel around the top, 1.2 mm around the bottom. Outer corners have 8 mm radius.
- **Front, per channel:** three 10.2 mm holes for the 4 mm sockets (VIN, GND, VOUT, 13.5 mm apart) and one window of 16.8 × 6.4 mm for the 2 × 6 header (VIN, GND, VOUT on two pins each, D0 to D3 and two grounds). The square-edged housing of a cable socket, 15.24 × 5.08 mm, has 0.30 mm to spare at the corners, and still 0.13 mm when the opening is 0.1 mm too small and 0.1 mm off its place.
- **Rear:** two USB-C openings of 14.0 × 8.0 mm with corners of 2.0 mm radius. A square-edged plug body of 12.35 × 6.5 mm, the largest in the USB-C standard, goes in with 0.28 mm to spare at the corners. One is the 15 V power input, one is data.
- **Top:** eleven light pipes, flush, and a 2 mm hole for the USER button.
- **Bosses:** seven, M3, tapped blind (drill 9 mm, thread 7 mm). The four front bosses stand free, the three rear ones grow out of the wall.
- **Milling:** the cavity is open to the bottom, so the inside is one setup. Top, front and rear need one setup each. The cavity corners have 4 mm radius and the pockets inside at least 3 mm, for a 6 mm end mill. The openings need smaller cutters: at most 4 mm for the USB corners (R 2.0) and at most 3 mm for the header windows (R 1.6). There are no undercuts.

## Ground and heat

- The three rear bosses (X 4, 72.5, 234) and their screws are masked from anodize. They connect the board's ground to the case at the USB side. The four front standoffs are isolated from the board: both outer copper layers are clear within 4.1 mm of the hole centre, the standoff reaches to 3.2 mm. So no current of a channel flows through the case, even when a standoff scratches the solder mask. The +12VA area on the third layer comes closer (1.85 mm) but lies inside the board. Measure the isolation of the front bosses before the three rear standoffs go in.
- The heat model (tb26 in `sim/REPORT.md`) covers the closed case in still air, standing on a desk. Four channels at 5 V and 1 A make 9.4 W: the top reaches 39 °C in a room of 25 °C. The hottest permitted use makes 15.3 W and just under 50 °C. Do not cover the top. Nothing has been measured.
- Six gap pads lead heat into the top, from the pass FETs of the four channels and from the two banks of resistors for the emulated battery resistance. The channel converters get no pad; the board spreads their heat. The pads are 1.5 mm thick. Pads 1 to 4 have a gap of 1.30 mm over the FETs in the model, which squeezes them by 13 %. Real FETs stand higher and leave 1.1 to 1.2 mm, 20 to 27 %. Pads 5 and 6 have a gap of 1.15 mm over the resistors in the model, which squeezes them by 23 %. The real parts are 0.55 ± 0.10 mm high, which leaves 1.1 to 1.3 mm. R601 and R701, the 3 W parts at one end, are 0.63 ± 0.25 mm high (YAGEO PA2512): 1.1 mm nominally, 25 %, but only 0.84 mm with the highest part, 44 %. So pads 5 and 6 are cut through on both sides of that resistor, and a high part cannot lift the pad off its neighbours.

| Pad | Size, X × Y | Gap in the model | Centre X, Y | On these parts |
|---|---|---|---|---|
| 1 to 4 | 6.5 × 7.7 mm | 1.30 mm | 9.65, 93.70 and every 57.2 mm to the right (66.85, 124.05, 181.25) | Q201 + Q202, Q301 + Q302, Q401 + Q402, Q501 + Q502 |
| 5 | 54 × 8 mm | 1.15 mm | 32.70, 47.60 | resistor bank of channel 1 (R601 to R612, R639, Q601) |
| 6 | 54 × 8 mm | 1.15 mm | 89.90, 47.60 | resistor bank of channel 2 (R701 to R712, R739, Q701) |

## Hardware

Prices and stock as seen on 2026-12-22. One set per instrument. None of it counts in the electronics BOM.

| Qty | Part | Maker's number | Source |
|---:|---|---|---|
| 7 | Standoff M3, 6 mm, hex 5.5, stud and thread | Würth Elektronik 971060321 | DigiKey 732-10384-ND, $0.33 |
| 7 | Countersunk screw M3 × 6, ISO 10642, A2 black | Accu SSK-M3-6-A2-BL | Accu, or any M3 × 6 ISO 10642 |
| 4 | Rubber foot 12.7 × 3.5 mm, black | 3M SJ-5012 (BLACK) | Mouser 517-SJ-5012BK, CAD 0.197, sold from 56 |
| 11 | Light pipe 3 mm, flush | Dialight 515-1301-0500F | Mouser 645-515-1301-0500F, CAD 0.871 at 10 |
| | *second source* | Bivar PLP2-500 | Mouser 749-PLP2-500, CAD 0.734 at 10 |
| 1 | Gap pad sheet 100 × 100 × 1.5 mm, 3.0 W/mK | t-Global TG-A3500F-100-100-1.5 | DigiKey 1168-TG-A3500F-100-100-1.5-ND, $9.55 |
| up to 2 | *only if needed:* gap pad 3.9 × 8 mm, 1.0 mm thick, 3 W/mK, for a high R601 or R701 | t-Global TG-A3500F, 1.0 mm, or any other of that kind | small sheet |

Cut from the sheet: four pads 6.5 × 7.7 mm for the pass FETs and two pads 54 × 8 mm for the resistor banks. Cut the two long pads through on both sides of R601 and R701, so that the piece over that resistor is on its own.

## Assembly

1. Stick the six gap pads on their parts on the board, at the places in the table above. Each small pad covers both pass FETs of its channel. On the first unit take the shell off again and look at the pads: every FET and every bank resistor must have left a mark. Measure R601 and R701 first: if one stands more than 0.75 mm above the board, use a piece of 1 mm sheet over it instead, 3.9 mm wide and 8 mm long, so that it fits between the two cuts and touches neither the pads beside it nor the neighbours R603 and Q601 (R703 and Q701). The gap there is then only about 1.0 mm, so the thin piece is hardly squeezed: look for a mark on both faces before you rely on it, and take the 1.5 mm piece again if there is none. Tighten the screws evenly; the shell must sit on its rim without force.
2. Lay the shell upside down. Put the board in with its front edge first, tilted about 5°, parts facing down. Slide the sockets into their holes, then swing the rear edge down. The board shifts by about 2.4 mm to the front as it seats.
3. Screw the seven standoffs through the board into the bosses. Hand tight, about 0.5 Nm.
4. Put the base plate on and fasten it with the seven M3 × 6 screws, about 0.5 Nm. Each screw engages 2.5 mm in its standoff.
5. Stick the four feet into their recesses.
6. Turn the instrument over and press the eleven light pipes in from outside, last of all.

**To open it again, pull the light pipes first.** They reach down to the LEDs and block the board on its way out.

## Checks

`checks/run_checks.sh` compares every body of the board's STEP file with the case (FreeCAD). Last result in `checks/fit_result.txt`:

- 1158 bodies on the board: none overlaps the shell, the base or the hardware. The smallest clearance to the shell is 0.3 mm, at the sockets.
- 35 hardware bodies: none overlaps the shell or the base. The gap pads touch their parts, as meant.
- The board can be put in and taken out along a free path with 0.2 mm clearance all around, by the motion in step 2.
- A square-edged USB-C plug body of 12.35 × 6.5 mm passes both rear openings with 0.28 mm of clearance, and a 2 × 6 cable socket passes all four header windows with 0.30 mm. With an opening 0.1 mm too small and 0.1 mm off its place there is still room everywhere.
- Under the four front bosses the outer copper layers are clear to 4.1 mm. Under the three rear ones there is only ground copper. The nearest track is 4.3 mm from a hole centre.

## To try on the first set

- The socket's body width (12 mm) comes from the maker's drawing. Try one socket in the shell before a series.
- Fixed double plugs with 19 mm pitch do not fit the 13.5 mm pitch of the sockets. Single 4 mm plugs do.
- The light pipes are a press fit after anodizing. If they sit loose, a drop of glue holds them.
- Try the USB-C cables you plan to use. The openings take plug bodies up to the largest size in the standard, but not thicker cable boots.
