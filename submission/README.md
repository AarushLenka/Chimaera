# Chimaera custom GDS submission (8x4)

Chimaera is an event-driven programmable protocol transducer. This package is the
8x4 (32 tile) implementation at a 20 ns clock on IHP SG13CMOS5L, built locally
with the pinned LibreLane image.

Jane Street confirmed in writing that 8x4 is permitted, that Tiny Tapeout
confirmed 8x4 as the maximum tile size for the March 2027 CMOS5L shuttle, and
that max-fanout rows against the Liberty default of 8 do not block acceptance
while slew, capacitance, setup, hold, DRC and LVS are clean. That reply is
quoted in `evidence/organizer-disposition.json`.

## Signoff (extracted parasitics, all three corners)

| Corner | Setup (ns) | Hold (ns) |
|---|---:|---:|
| nom_fast_1p32V_m40C | +11.160 | +0.092 |
| nom_typ_1p20V_25C | +7.803 | +0.289 |
| nom_slow_1p08V_125C | +0.446 | +0.621 |

Zero setup, hold, max-slew and max-capacitance violations at every corner. Zero
routing DRC, zero Magic DRC, zero KLayout DRC, zero illegal overlaps, zero LVS
errors, zero antenna violations. Utilisation 0.621.

**Max fanout: 42 rows at every corner**, all signal nets (fanout 9-14) counted
at the Liberty default limit of 8; the signoff SDC value is 10. These are
recorded, not waived. `evidence/fanout-classification.log` is the exact list.

## Files

- `gds/`, `lef/`, `nl/`, `pnl/`, `sdc/`: exact final views of the signoff run.
- `stub/`: blackbox interface with VPWR/VGND.
- `evidence/signoff/`: compressed per-stage reports and logs of the full G4 run.
- `evidence/extracted/`: exact final ODB and nominal SPEF, gzip.
- `evidence/eco-lineage/`: every ECO, placement and classification script, plus
  the resolved 8x4 config, so the repair is reproducible.
- `evidence/original-precheck/`: Tiny Tapeout precheck of these exact GDS bytes.
- `evidence/package-gate-simulation/`: six zero-delay gate tests on the shipped
  netlist.

## Not done here

Hosted workflow and portal acceptance remain open (`NOT_RUN`, `NOT_SUBMITTED`).
The build run lives under `scoping/8x4/runs/`, which git ignores; the evidence
folders and the scripts above are the shipped record.

Check with:

```sh
python3 scripts/verify-custom-gds.py --require-ready
```
