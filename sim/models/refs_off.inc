* Instrument without power: rails are only their own loads and capacitors.
ROFF_v12 v12 0 1.5k
COFF_v12 v12 0 20u
ROFF_v5 v5 0 200
COFF_v5 v5 0 20u
ROFF_v3 v3 0 500
COFF_v3 v3 0 10u
ROFF_vref vref 0 10k
ROFF_vofs vofs 0 10k
ROFF_vlim vlim 0 10k
ROFF_vthup vthup 0 10k
ROFF_vthdn vthdn 0 10k
ROFF_vthrev vthrev 0 10k
ROFF_vtrk vtrk 0 10k
.include devices_off.lib
.include devices.lib
.include vendor/OPAx192.lib
.include vendor/OPAx991.lib
.include vendor/TLV906x.lib
