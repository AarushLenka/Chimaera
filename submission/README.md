# Chimaera custom GDS submission (8x4)

Chimaera is an event-driven programmable protocol transducer. This package is the
8x4 (32 tile) implementation at a 20 ns clock on IHP SG13CMOS5L, built locally
with the pinned LibreLane image. ClassicFanout uses run-antenna-eco.py and eco-antenna-loads.tcl to split signal nets that exceed eight loads after antenna repair. Each split precedes a full detailed routing pass.

Jane Street confirmed in writing that 8x4 is permitted, that Tiny Tapeout
confirmed 8x4 as the maximum tile size for the March 2027 CMOS5L shuttle, and
that max-fanout rows against the Liberty default of 8 do not block acceptance
while slew, capacitance, setup, hold, DRC and LVS are clean. That reply is
summarised in `evidence/organizer-disposition.json`.

## Signoff (extracted parasitics, all three corners)

| Corner | Setup (ns) | Hold (ns) |
|---|---:|---:|
| nom_fast_1p32V_m40C | +11.151 | +0.108 |
| nom_typ_1p20V_25C | +7.742 | +0.296 |
| nom_slow_1p08V_125C | +0.354 | +0.625 |

Zero setup, hold, max-slew and max-capacitance violations at every corner. Zero
routing DRC, zero Magic DRC, zero KLayout DRC, zero illegal overlaps, zero LVS
errors, zero antenna violations. Utilisation 0.623.

All three corners have zero max-fanout findings at the Liberty limit of 8. The signoff SDC limit is 10.
See `evidence/fanout-classification.log` for the classifier output.
Slow-corner setup slack is +0.354099 ns. The user-approved setup regressions are recorded in evidence/gate-result.json.

## Files

- `gds/`, `lef/`, `nl/`, `pnl/` and `sdc/` contain the final views of the signoff run.
- `stub/` contains the blackbox interface with VPWR and VGND.
- `evidence/signoff/` contains the compressed reports and logs from `g7b-fanout-antenna`.
- `evidence/extracted/` contains the final ODB and nominal SPEF compressed with gzip.
- `evidence/eco-lineage/` contains the ECO scripts and input configuration.
  The resolved configuration is in `evidence/resolved.json`.
- `evidence/original-precheck/` records the Tiny Tapeout precheck of these exact GDS bytes.
- `evidence/package-gate-simulation/` records six zero-delay tests on the included netlist.

## Not done here

Hosted workflow and portal acceptance remain open (`NOT_RUN`, `NOT_SUBMITTED`).
Git ignores the local run under `scoping/8x4/runs/`. The package includes
the evidence and scripts listed above.

Run this check from the repository root once the package is in `submission/`.

```sh
python3 scripts/verify-custom-gds.py --require-ready
```
