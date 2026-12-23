# Quad Power Profiler

This is a four-channel current profiler and programmable supply in a milled aluminum case. In source mode a channel powers your device. In ammeter mode it is connected in series between your own supply and the device. In both modes every channel records the current from 200 nA to 1 A at 100,000 samples per second.

![Rendering of the instrument](docs/images/instrument_hero.jpg)

**This is a design, not a tested instrument.** It has been simulated, but nobody has built one, and nothing has been measured. There is no firmware yet. All figures on this page come from simulations and data sheets.

## What it does

| Feature | Value |
|---|---|
| Channels | 4, sampled at the same moment with 16 bits |
| Source mode | 0.8 to 5.0 V, up to 1 A per channel |
| Ammeter mode | for supplies of 0.8 to 5.0 V; the channel drops up to 90 mV at 1 A |
| Current ranges | 5 per channel, switched in hardware; after a load step the reading is within 5 % in 2 to 100 µs |
| Error after calibration | 2.9 % at 200 nA, 0.6 % at 1 µA, for 99 % of 3,000 simulated units at the temperature of the calibration |
| Current limit | 1.24 to 1.38 A, depending on the unit |
| Battery resistance | channels 1 and 2 can add 0.12 to 220 Ω with real resistors, to imitate a weak battery |
| Logic inputs | 4 per channel, 0 to 5 V, threshold at half of the output voltage |
| Connectors | per channel three 4 mm sockets (VIN, VOUT, GND) and a 2 × 6 pin header; one USB-C port for power and one for data |
| Power | USB-C charger with 15 V at 3 A; with 5 V or 9 V only the microcontroller runs and the channels stay off |
| Cost of the electronic parts | $76.40 for one unit, $51.17 each for 100; the bare board, assembly, case and case hardware are extra |

## Limits to know before you build or use one

- Small readings drift while the case warms up. With all four channels sourcing 5 V at 1 A, the amplifiers get 17 K warmer, and the error at 200 nA grows to 30 %. Measuring the zero again, with the output disconnected, brings it down to 13 %.
- The 200 nA figure needs a calibration of every unit. It also assumes a leakage at the output of 0.1 to 10 nA, which the data sheets do not guarantee.
- With four channels sourcing 5 V at 1 A, the room can be up to 39 °C. If the battery resistance banks also run at their limit, the room limit drops to 33 °C, and the case reaches 50 °C in a 25 °C room. The limit comes from comparators that are rated for 70 °C.
- In ammeter mode you tell the instrument the voltage of your supply without a load. If the real voltage is higher, it can reach your device for some milliseconds. Do not connect a device that cannot tolerate the full no-load voltage of the supply.
- In ammeter mode, ripple and load pulses together may move the voltage at VIN by 0.15 V peak to peak at most. VIN has no fuse.
- The serial link between the converters and the microcontroller works on paper for typical chips, but not for every chip that the data sheets allow. Each board needs a pattern test, cold and warm.
- Currents that change faster than 50 kHz fold back into the reading. The amplifier passes up to 92 kHz, and there is no steep filter.

`DESIGN.md` explains the circuit and has the full list of limits.

## Files

| Path | Content |
|---|---|
| `boards/quad_power_profiler/` | KiCad project with schematic, 4-layer board and libraries |
| `mech/` | STEP files of the case, engraving, hardware list, and `ENCLOSURE.md` for the assembly |
| `mfg/` | Gerbers, drill files, placement file, parts list with prices, and `ORDER.md` |
| `sim/` | ngspice tests, heat and copper models, and `REPORT.md` with every result; `fw_rules.py` is a Python model of the protection rules for the firmware |
| `review/` | ten design reviews, and `RESOLUTION.md` with what changed after each; a language model wrote them, not a person |

## Open the project

You need KiCad 10.99, the development version. KiCad 10 cannot open the files. `mfg/quad_power_profiler/drawings/` has PDFs of the schematic and of the assembly.

## Build one

Start with `mfg/ORDER.md`. It lists what to order, what to tell the board maker, and which measurements come first. The board maker I had in mind makes at least five boards and assembles at least two.

You have to buy the microcontroller yourself, a Nordic NRF54LM20A-QGAA-R7. Nothing else fits in its place. The three sources I checked in December 2026 had no stock.

## Run the simulations

You need ngspice, KiCad 10.99, and Python with numpy, scipy, matplotlib, pillow and pyamg. `kicad-cli` has to be in your path, or set `KICAD_CLI` to it. Two tests also need amplifier models from Texas Instruments. They are under TI's copyright and not included here. `sim/models/vendor/README.md` says where to get them.

```sh
cd sim
./run_schematic.sh
python3 make_report.py
```

All tests together take half an hour to an hour on 32 cores.

## License

Copyright 2026 i2cjak. This project is open hardware under the CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P-2.0). The text is in `LICENSE`.

The footprints and symbols from the KiCad libraries stay under CC BY-SA 4.0 with KiCad's exception for designs.
