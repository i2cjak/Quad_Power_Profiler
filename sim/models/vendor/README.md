# Amplifier models from Texas Instruments

The tests of the current-sense amplifier (`tb01`) and of the control loop (`tb04`) compare the compact models of this project with TI's own SPICE models. TI's files are under TI's copyright, so they are not in this repository. All other tests run without them.

Download the PSpice models from the product pages, unpack them and save the netlists here under these names:

| Save as | Model | Product page | Revision used here |
|---|---|---|---|
| `OPAx192.lib` | subcircuit `OPAx192` | <https://www.ti.com/product/OPA2192> | Final 1.7, 26 August 2022 |
| `OPAx991.lib` | subcircuit `OPA2991` | <https://www.ti.com/product/OPA2991> | Rev. B |
| `TLV906x.lib` | subcircuit `TLV9062` | <https://www.ti.com/product/TLV9062> | Rev. D |

Then make two changes:

1. Add `noisy=0` to every resistor that uses the model `R_NOISELESS`. ngspice ignores `T_ABS` and would add the thermal noise of these resistors.
2. Add `_991` to the name of every helper subcircuit in `OPAx991.lib`, and `_906` in `TLV906x.lib`. The two files use the same names and are loaded together.
