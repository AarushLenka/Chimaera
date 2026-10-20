# Chimaera custom GDS submission

Jane Street confirmed to the project author that a locally hardened GDS is an
acceptable submission route, with matching LEF/Verilog, ECO scripts, exact tool
and PDK versions, timing reports, and a passing Tiny Tapeout precheck. This
records the author's supplied correspondence; it is not a claim of shuttle
acceptance.

The package preserves the `cmos5l-residual-sizing-20261019` implementation at
6x4 tiles and a 20 ns clock. `MANIFEST.json` binds every packaged artifact by
SHA-256 and records the build inputs and outstanding gates. The source build
used a dirty worktree; its historical revision and patch are retained under
`evidence/baseline-provenance`. A future packaging commit identifies these
files, and must not be presented as the commit from which this layout was built.

## Files and workflow

- `gds/tt_um_chimaera.gds`: exact preserved final GDS.
- `lef/tt_um_chimaera.lef`: matching final physical abstract.
- `stub/tt_um_chimaera.v`: blackbox interface extracted from the matching powered
  netlist, including VPWR and VGND. It contains no functional implementation.
- `nl/tt_um_chimaera.nl.v`: complete matching unpowered functional netlist.
  The custom GDS action receives this Verilog file so the existing gate-level
  regression tests run against the implementation being submitted.
- `pnl/tt_um_chimaera.pnl.v`: powered netlist used for physical connectivity.
- `sdc/`: exact timing constraints.
- `eco/historical/`: original ECO preparation, placement, routing and verification
  scripts, preserved without editing their historical paths or assertions.
- `evidence/`: complete compressed stage reports/logs, original precheck reports,
  final metrics, resolved config, ECO manifests, fanout classification and
  hash-bound power-grid probe.
- `evidence/extracted/`: gzip-compressed exact final ODB and extracted nominal
  SPEF, hash-checked against the preservation archive, for independent timing
  replay with the matching netlist, SDC and pinned corner libraries.

The repository workflow uses the official `custom_gds` action at immutable
CMOS5L branch commit `3412659307918422f3f0727917cf9b499aaca588`, with support tools
`d66cf179e7bc4d296362ab7e2e3b344dc3c4f665`. The action copies the checked-in
GDS/LEF/netlist and generates publication metadata. It does not rebuild the RTL.
The RTL remains in `src/` for functional development and reproducibility review.
Precheck and gate simulation remain separate workflow jobs. The
`submission_readiness` job requires fanout closure as well; a successful artifact
upload alone does not mark this package ready.

## Verified result and remaining work

The original exact-GDS precheck passed. The recorded physical auditor passes
with the hash-bound power-grid supplement. All three corners have zero setup,
hold, max-slew and max-capacitance violations, with these worst slacks:

| Corner | Setup slack (ns) | Hold slack (ns) |
|---|---:|---:|
| Fast | 11.099394 | 0.024949 |
| Typical | 7.946536 | 0.241320 |
| Slow | 0.780616 | 0.597973 |

The max-fanout reports contain **428 applicable unresolved findings per corner**:
392 clock and 36 signal nets. These are not waived. Timing, DRC/LVS and precheck
passes do not clear this separate obligation. A further physical ECO would be a
new implementation and would require fresh extraction and complete signoff.

Fresh isolated package precheck and gate simulation are run with
`scripts/check-custom-gds-local.py`; their current work directory is
`.local-cmos5l/custom-gds-validation-20261020`. The packaged netlist passed all
six UART/I2C/SPI gate tests using a generated zero-delay copy of the pinned
IHP models; the source PDK models use timing-check delayed signals unsupported
by Icarus. The model transformation, hashes, final log and XML are retained in
`evidence/package-gate-simulation/`. Fresh package precheck passed on 2026-10-20;
its full reports/log and GDS-bound status are in `evidence/package-precheck/`.
The worker status retains the initial failed GL attempt; the separate final
GL log/XML and `evidence/LOCAL-VALIDATION.json` record the successful retry. Original
RTL/config snapshots match the preservation archive and are in `evidence/source/`.
Hosted workflow execution and
portal submission/acceptance are still pending. Do not describe this package as
submission-ready until the readiness gate passes.

## Inspecting and validating

```sh
rtk proxy python3 scripts/verify-custom-gds.py
rtk proxy python3 scripts/verify-custom-gds.py --require-ready
rtk proxy gzip -cd submission/evidence/signoff/12-openroad-stapostpnr/summary.rpt.gz
```

The second command intentionally fails while fanout is unresolved. The
historical scripts document a sequence of checkpoint-based local experiments;
they are not a portable one-command RTL rebuild. Recover original checkpoints
into a fresh directory using the retained archive manifest and hashes before
replaying any historical script. Never replay them over the passing run.

Tools: LibreLane 3.1.0.dev3, OpenROAD
`dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`, KLayout 0.30.9, Magic 8.3.674,
Yosys 0.66 (`86f2ddebce7e98ce7cacc27e8a5c14cb53b51b51`), Netgen 1.5.320,
and the exact container digest recorded in `MANIFEST.json`. The IHP-Open-PDK
revision is `2bbec755dc67ca3db0261c3d6163e15735d66710` (ihp-sg13cmos5l).
Original precheck Python package versions and script hashes are retained in
`evidence/original-precheck/PROVENANCE.json`.
