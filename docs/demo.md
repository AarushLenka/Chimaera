# Demonstrate and submit Chimaera

## Short description for the entry

Chimaera is a two-context, event-driven protocol emulator for IHP
SG13CMOS5L. A host compiler turns edge conditions, deadlines and pin
actions into up to 32 loadable states. On separate SPI buses it regenerates
one allowed command and leaves the downstream bus idle for the other
255 byte values at the tested rate. After layout freeze, new programs
performed a JTAG IDCODE scan and produced a digital WS2812B pixel.
Independent pin decoders check the same serial loads and transactions
at RTL and on the preserved zero-delay gate netlist. The write-up covers
repeatable faults, timing contracts, physical closure and AI assistance.

## One-minute demonstration

Prepare the [environment](verification.md) first. Have the
[guard trace](plots/guard.svg), [scan](plots/scan.svg) and
[pixel control](plots/pixel.svg) open. Use live RTL for the short sequence.
Use saved gate results for comparison and identify them as simulation.

| Time | Show | Say |
| --- | --- | --- |
| 0–10 s | [Block diagram](architecture.svg) | “The host writes a state table. Here are two contexts sharing the table. Watch the second set of SPI wires once the host goes idle.” |
| 10–25 s | Run the first command below, then show the aligned traces | “The same select interval carries 03 or 02. For 03 the second bus selects and clocks eight bits. For 02 both select and clock stay idle. The separate marker still fires.” |
| 25–35 s | Show the sweep output | “All 256 opcodes went in at one fixed spacing. One came out. This is a one-byte gate.” |
| 35–48 s | Show the TAP trace and pixel control | “Two new programs after layout. The scan peer changes one ID bit. The pixel decoder catches an illegal high pulse.” |
| 48–60 s | Show the second command and [signoff](physical.md) | “The same checks run on the matching gate netlist. The timing margins come from extracted analysis. Here is the hash of the layout.” |

```sh
python3 scripts/pin-tests.py --case guard --case sweep
sha256sum submission/gds/tt_um_chimaera.gds
```

For a longer walkthrough, run `--case reconfigure` to see a program swap
and `--case fault` to show deterministic injection and release. Repeat
with `--gates` after setting up the pinned models.

## Owner checklist

- [ ] Use the public [submission-8x4 branch](https://github.com/AarushLenka/Chimaera/tree/submission-8x4).
      Record the exact candidate SHA, permalink and run URLs printed below.
      Keep the tested checkout at that revision. The [freeze checkpoint](https://github.com/AarushLenka/Chimaera/commit/c93359ad7fb6a0ebe78f86ce3668a4a226a30aea)
      identifies the first published g7b snapshot. Later software and
      documentation have their own tested revision.
- [ ] Check [Actions](https://github.com/AarushLenka/Chimaera/actions?query=branch%3Asubmission-8x4)
      for the exact head. Inspect GDS, precheck, gate tests, readiness,
      viewer, the separate shuttle release, docs and both test jobs.
      Keep the run-specific receipts. Download the PDF and check the pinout.
- [ ] Run the [package and test instructions](verification.md). Compare
      both official artifacts as below, including the full netlist. The
      interface-only black box is kept separately in [stub](../submission/stub/).
- [ ] Include the [competition report](report.md), AI assistance section,
      [programming examples](../chimaera/examples/loaded/), [test matrix](verification.md)
      and [physical report](physical.md) with the exact revision.
- [ ] Check the [Jane Street FAQ and final form](https://blog.janestreet.com/protocol-emulator-asic-competition/)
      and [Tiny Tapeout instructions](https://www.tinytapeout.com/competitions/jane-street-tt-protocol-emulator/)
      for changes. The announced deadline is **18 January 2027, 11:59 pm AoE**.
      The announcement currently points to a forthcoming final form.
      A sign-up for updates is separate from entry.
- [ ] Confirm eligibility, contact details, final repository, revision and
      any requested shuttle fields personally. If a form only reads the
      default branch, resolve that requirement with the organizers before
      selecting a different revision. Submit only through the official
      process and save the confirmation. CI success alone is not acceptance.

### Bind the evidence to a commit

Run in the clean, tested checkout on Linux with authenticated GitHub CLI,
the pinned `tt/` directory and Bash. The commands read remote state and
download artifacts into a new temporary directory.

```sh
set -euo pipefail
repo=AarushLenka/Chimaera
sha=$(git rev-parse HEAD)
test "$(git ls-remote origin refs/heads/submission-8x4 | cut -f1)" = "$sha"
echo "https://github.com/$repo/tree/$sha"
gh run list --repo "$repo" --event push --branch submission-8x4 --commit "$sha" --json headSha,name,conclusion,url
receipts=$(mktemp -d)
for wf in gds shuttle; do
  id=$(gh run list --repo "$repo" --event push --branch submission-8x4 --commit "$sha" \
    --json name,databaseId --jq ".[] | select(.name == \"$wf\") | .databaseId")
  test "$(gh run view "$id" --repo "$repo" --json headSha --jq .headSha)" = "$sha"
  gh run view "$id" --repo "$repo" --exit-status
  gh run download "$id" --repo "$repo" -n tt_submission -D "$receipts/$wf"
  python3 scripts/verify-submission-route.py \
    --submission-dir "$receipts/$wf/tt_submission" --expected-commit "$sha"
done
```

Each upload contains the metadata, license and documentation alongside
a `tt_submission/` directory. Its marker must equal the tested revision.
The GDS, LEF and published `.v` must agree with the
[manifest](../submission/MANIFEST.json). The generated OASIS is a
derived file. The sealed package retains its original status and source
lineage. Save subsequent run evidence separately.
