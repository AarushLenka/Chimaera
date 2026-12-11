# 8×4 rebuild scoping — closing max-fanout by using the competition's area allowance

Status: scoping only. Nothing in this directory builds or replaces the submission.
The 6×4 package in `submission/` is untouched and remains the shippable artifact.

## 1. What this decides

The competition permits **8×4 tiles (~1.0 mm²)**. The current implementation uses
**6×4**. The one unresolved acceptance item — 428 max-fanout findings at limit 8 —
was measured to be unreachable at 6×4: a clock tree with 8 sinks per leaf needs
**772 leaves instead of 392**, and both attempts to build it drove detailed
routing to a floor of 336 / 988 violations instead of 0.

The open question this scoping answers is narrow and concrete:

> Does the remaining 33.9% of permitted die area make fanout-8 routable at 0 DRC,
> and what does that cost in schedule and timing margin before 18 January 2027?

## 2. Frozen baseline — do not disturb

The 6×4 submission chain is the deliverable and must stay byte-identical.

| Item | Value |
|---|---|
| Branch holding it | `Chimaera` at `ee3a34f` |
| Scoping branch | `scoping-8x4` (created at `ee3a34f`, no commits) |
| `submission/MANIFEST.json` | `78bd2bf09f0e2a695d7485aaa5009a602a93a6d147fde6fdea00d5b869206e5c` |
| `submission/gds/tt_um_chimaera.gds` | `ff87a5a21c3f39eaf80cefd0463491b97e6564252a05253065220aa94b8e998c` |
| Verifier chain | `verify-custom-gds.py`, `verify-submission-route.py`, `audit-physical-signoff.py` — all PASS |

Files that encode the 6×4 decision and must **not** be edited during scoping:
`info.yaml` (`tiles: "6x4"`), `src/user_config.json`, `src/config_merged.json`,
`submission/**`. This scoping work is additive: a separate config, a separate
run directory, and new parameterised checks. Nothing under `src/` or
`submission/` is modified.

## 3. Platform support — verified, not assumed

Both prerequisites already exist in the pinned toolchain, so no tool work is
required to change tile count:

- `tt/tech/ihp-sg13cmos5l/def/tt_block_8x4_pgvdd.def` — present (rows: `DO 3580
  BY 1 STEP 0.48`, DIEAREA 1724160 × 710640 dbu).
- `tt/tech/ihp-sg13cmos5l/tile_sizes.yaml` — `8x4: "0 0 1724.16 710.64"`.
- `tt/project.py:483 create_user_config()` derives both `DIE_AREA` and
  `FP_DEF_TEMPLATE` directly from `info.yaml`'s `tiles`, so the tile change is a
  one-field edit upstream, not a hand-built floorplan.

## 4. Measured area (G1 — done)

Floorplan-only run through `OpenROAD.Floorplan` with the 8×4 config:
`scoping/8x4/runs/fp-check/` (flow complete, `final/metrics.json` present).

The 8×4 DEF template applied cleanly and the die bbox is exactly the pinned
tile size, so no manual floorplanning is involved.

| | 6×4 (packaged) | 8×4 (measured) | Δ |
|---|---:|---:|---:|
| Die (µm) | 1289.28 × 710.64 | 1724.16 × 710.64 | +33.7% |
| Die area (µm²) | 916,214 | 1,225,260 | +33.7% |
| Core area (µm²) | 902,417 | 1,208,170 | **+33.9%** |
| stdcell util, packaged netlist | 0.8255 | **0.6165** | −0.209 |
| stdcell util, fanout-8 netlist (est.) | 0.8368 | **0.6251** | −0.212 |
| Core aspect ratio | 1.81 | 2.43 | wider |

The aspect ratio change is the main new cost: the core gets 34% wider while
staying the same height, so signal and clock wires to the far columns get longer.

## 5. Why 8×4 targets the actual failure mechanism

The fanout blocker was never an area shortage in the usual sense: the extra ~380
clock buffers cost only **~9,000 µm²** (380 × 23.6 µm², measured from
`design__instance__area__class:clock_buffer = 13,491.9` over 572 instances), or
about 1% of the design. The failure was **congestion**, and the 6×4 runs show it
in their own configuration:

| Run | Requested `PL_TARGET_DENSITY_PCT` | Achieved util | Outcome |
|---|---:|---:|---|
| Packaged | 70 | 0.8255 | route DRC 0 |
| `fanout-cts8-5` | **50** | 0.8368 | floor at 336 DRC after 128+ iters |

The fanout-8 attempt asked the placer to spread to 50% and the fixed 6×4 die
could not deliver it — the placer had no room, so it packed at 0.8368 and routing
never recovered. At 8×4, a 50–65% target is physically reachable (0.6165 actual),
so the placer gets the spreading it was asking for. That is the mechanism being
tested, and it is the reason this is worth trying rather than a rerun of a failed
experiment.

## 6. Exact config delta

Two keys, both derived from `info.yaml` in the real flow:

```
DIE_AREA        : "0 0 1289.28 710.64"  ->  "0 0 1724.16 710.64"
FP_DEF_TEMPLATE : tt_block_6x4_pgvdd.def -> tt_block_8x4_pgvdd.def
```

Everything else (`CLOCK_PERIOD = 20`, `RT_MAX_LAYER = Metal4`,
`PNR_CORNERS`, `PL_TARGET_DENSITY_PCT`, margins, `MAX_FANOUT_CONSTRAINT = 10`)
stays as-is. The runnable scoping config is `scoping/8x4/config-8x4.json`; it is
a copy of `src/config_merged.json` with those two keys replaced and the `dir::`
paths rebased, so it runs without touching `src/`.

## 7. Repo changes required if the experiment succeeds

On `scoping-8x4` only, in this order:

1. `info.yaml` — `tiles: "8x4"`, and drop the "24 tiles" comment.
2. `scripts/local-harden.sh` — the guard at line 35 refuses any allocation other
   than 6×4; it must accept 8×4.
3. Regenerate `src/user_config.json` and `src/config_merged.json` via
   `tt_tool.py --create-user-config --ihp`, then confirm `DIE_AREA` and the DEF
   template before running anything.
4. Re-run the full flow, then re-package with the existing pipeline
   (`prepare-custom-gds.py` → precheck → `prepare-verified-eco-package.py`).

The five guard scripts hardcode the 6×4 footprint (`verify-custom-gds.py:24,38`,
`verify-submission-route.py:68,74`, `audit-physical-signoff.py:131,235`,
`audit-fanout-applicability.py:198`, `prepare-custom-gds.py:99`). They are part
of the argument that the 6×4 package is valid, so parameterising them in place
would weaken that argument. This scoping therefore adds 8×4 variants under
`scoping/8x4/checks/` instead of editing them.

## 8. Experiment plan and measured cost

Full 6×4 signoff measured **3.72 h** of step runtime (31 steps with
`runtime.txt`), dominated by `19-magic-drc` at **170 min** and
`01-openroad-detailedrouting` at **37 min**. Everything up to floorplan is
minutes; the cost is at the end.

| Gate | Question | Cost | Kill if |
|---|---|---|---|
| G1 | Does the 8×4 template apply and what is the core area? | ~7 min | — (**done, passed**) |
| G2 | Post-CTS, fanout-8 tree, all-corner STA vs 6×4 baseline | ~30 min | slow-corner setup slack < 0.2 ns (baseline +0.7806) — **done, passed**: +4.3119 post-CTS, costs 0.307 ns vs the 6×4 control |
| G3 | Does detailed routing reach 0 without repeated antenna reroute? | ~40–120 min | DRT floor > ~50 after 64 iters — **done, passed**: 0 DRC in 5 h 48 m over 4 passes |
| G4 | Full signoff: DRC/LVS/Magic/KLayout/antenna 0, TT precheck PASS | ~4 h | any nonzero DRC/LVS |

Budget: three G2–G4 attempts is roughly 12 h of compute, which fits comfortably
in the 40 days to 18 January 2027. The binding constraint is review and
re-packaging time, not machine time.

## 9. Risks

1. **Timing margin erosion.** Slow corner is +0.7806 ns setup / +0.5980 ns hold.
   A core 34% wider means longer wires; this is the most likely way the rebuild
   loses. G2 measures it before any routing expense.
2. **Utilization is now low enough to hurt.** At 0.6165 the placer has freedom,
   but long global routes can cost more than the congestion it saves. G2/G3
   decide this empirically.
3. **Clock skew across a 2.43 aspect ratio.** 6,173 clocked sinks spread over a
   wider area; the clock tree may need more levels, which reintroduces delay.
4. **Shuttle allocation is not ours to assume.** The competition permits 8×4; the
   Tiny Tapeout shuttle and the custom-GDS route may not. Confirm before
   spending the 12 h.
5. **A successful rebuild discards a verified package.** All current evidence,
   precheck and audit bind the 6×4 GDS. Nothing from that chain transfers.

## 10. Open questions for Jane Street / Tiny Tapeout

Ask before G2, by email to `asic-competition@janestreet.com`:

1. Is 8×4 confirmed available for this entry, given the current 6×4 allocation?
2. Does a LibreLane max-fanout *metrics* finding (not a GDS DRC error) affect
   acceptance? The Tiny Tapeout precheck reads the GDS and does not evaluate
   fanout, so the answer may be that this is a non-issue.
3. If the answer to (2) is "non-issue", the 8×4 rebuild is optional and the
   existing package can be submitted as-is.

## 10a. Measured outcome of G1–G3 (2026-12-10)

Evidence: `runs/g2-fanout8/` (flow), `runs/g2-all-corner/` (post-CTS STA),
`runs/ref6x4-cts8-all-corner/` (6×4 control), `runs/g3-extracted-sta/` (RCX +
signoff STA). Full detail and caveats in `flow.md`, 2026-12-10.

Routing, which was the blocker, is solved: **0 DRC** where the 6×4 fanout-8
attempt floored at 336 after 64 iterations. Global-routing usage falls from
58.50% to 43.91% on the same absolute demand.

The fanout finding shrinks but does not close: **428 → 44** violators, the same 44 at
every corner, in the signoff `checks.rpt` max-fanout summary line. (An earlier revision of
this section said 58/59/62; that was a miscount from raw `(VIOLATED)` lines, corrected
against the `max fanout violation count` lines of the three corner reports.)

Signoff timing still closes, with less room: slow-corner setup **+0.4010 ns**
against the packaged **+0.7806 ns**, hold +0.6210 against +0.5980, zero setup and
hold violations at all corners.

Two new costs that the 6×4 package does not have: **287 max-slew violators at the
slow corner** (0 at typ/fast) and **14/15/18 max-cap violators** (slow/typ/fast;
package: 0). These need a repair pass before G4 can be attempted, and this build
ran `PL_TARGET_DENSITY_PCT = 60` against the package's 70, which is an open
variable rather than a settled one.

## 10b. Density is not the lever, and the repair is mostly cheap (2026-12-10)

Two follow-up measurements, both recorded in `flow.md` 2026-12-10.

**Density 70 is inert on this design.** `runs/g2-d70/` (
`config-g2-d70.json`, the same config with only `PL_TARGET_DENSITY_PCT` 60 -> 70)
reached global routing in 12 minutes with utilisation 0.6192 against 0.6189, and
**identical** electrical counts: 1176 slow-slew, 1082 typ-slew, 1247 slow-fanout,
12 slow-cap. The placer is nowhere near either target, so the knob is an upper
bound that does not bind at 8×4. The run was stopped at detailed routing; it
cannot answer the slew question and a 6-hour route would not change the counts.

Those in-flow counts matter on their own: the Classic flow's
`Checker.MaxSlewViolations` / `Checker.MaxCapViolations` read exactly these
metrics, so the 8×4 build **fails the flow's own electrical gates** where the
packaged 6×4 passes them at 0/0. Fanout is unchecked by default
(`MAX_FANOUT_VIOLATION_CORNERS` is empty), which is why 428 was survivable.

**The repair is cheap and almost complete.** `checks/repair-screen.tcl`
(`runs/repair-screen/`) reads the routed 8×4 ODB plus the extracted SPEF, tightens
transition/capacitance limits only on pins already violating, and runs
`repair_design`. One round, 46 buffers, +400 µm² (749,510 -> 749,910):

| | before | after round 1 | after rounds 2-3 |
|---|---:|---:|---:|
| max fanout (per corner) | 44 | **0** | 0 |
| max slew, slow | 287 | 27 | 27 |
| max cap, slow/typ/fast | 14/15/18 | 3/4/4 | 3/4/4 |

The 27 slew and 11 cap pins left are marginal (worst slew 2.73 ns against a
2.5074 ns limit) and `repair_design` declines to touch them in two further rounds
— no more upsizing or buffering is available at that net. This is a **screen on
estimated parasitics for the new cells, not a measurement**: closing the residual
would require rerouting, re-extraction and a fresh signoff, and even then the
8×4 build carries a nonzero electrical finding the package does not have.

## 11. Recommendation

Do (2) first — it is an email that may delete the entire engineering task.

That advice got stronger in light of §10b. Measured, at the cost of one route and two
hours of screens:

- the wide core **does** fix routing (0 DRC where 6×4 floored at 336) and it **does**
  improve signoff fanout (428 → 44);
- it **does not** come out electrically clean: 287 slow-slew and 14/15/18 cap pins that
  the 6×4 package does not have, and that the flow's own checkers enforce;
- density is not a lever on it (§10b), and the cheap repair pass clears fanout entirely
  but stops at a 27-slew / 11-cap residual.

So the 8×4 rebuild is not a free win, and it is not a "rerun the flow with more area"
task either: a clean 8×4 needs a post-route ECO that the pinned flow does not provide,
plus a reroute and a fresh G4. Against that, the shippable 6×4 package is verified and
done. Recommendation: send the email, and only start G4 work on 8×4 if the answer makes
the 428-row fanout finding an acceptance problem — in which case §10b says the fix is a
resize-and-reroute campaign, not a config change.
