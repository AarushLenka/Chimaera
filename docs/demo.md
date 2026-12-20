# Demonstrate Chimaera in one minute

## Short description for the entry

Chimaera is a programmable two-context protocol emulator. One load
converts every SPI byte to UART with the host idle. Another injects
seeded errors while an independent context marks the original input.
The same routed hardware also runs a JTAG scan, a PS/2 transmitter and
a pixel pattern. The report follows a one-clock timing error from the
pins to the reload arbiter. It includes the compiler, independent
decoders, gate comparisons, extracted timing and AI assistance.

## One-minute demonstration

Prepare [Python and Icarus](verification.md) first. Open the
[bridge capture](plots/bridge.svg), [marked transfer](plots/intervene.svg)
and [verification table](verification.md). The command runs fresh RTL.
The plots come from the recorded pin experiments.

```sh
python3 scripts/pin-tests.py --group serial
```

| Time | Show | Say |
| --- | --- | --- |
| 0–10 s | Launch the command and open [bit0](../compiler/examples/loaded/bridge.chi) | “The host loads fourteen rows and stops clocking. This row sends the low bit of whatever just arrived.” |
| 10–22 s | Align C7 and 04 at CS rise | “SPI sends the high bit first. Two samples after deselection, UART starts. At sample 52 the two data bits differ.” |
| 22–32 s | `distinct` and `rejected` | “All 256 byte values came through. Flip one captured sample and the decoder catches it.” |
| 32–46 s | Marker and `changed` | “Now A5 can turn into 25. A second context still sees A5. All sixteen were marked, thirteen changed, and an ordinary 25 stayed unmarked.” |
| 46–53 s | `lost` and `recovery` | “There is one byte of storage. This A6 arrived during transmission and was lost. The next properly spaced 42 passed.” |
| 53–60 s | [Gate comparison](verification.md) and [layout](physical.md) | “We repeated the conversion in four gate batches. The other programs use that same layout. The 50 MHz timing result comes from extracted analysis.” |

The [programming guide](programming.md) gives the exact binding and
recovery sequence. For a longer demonstration run `--group lab` for
PS/2 and SPI jitter, `--case guard --case sweep` for the framed command
gate, or `--case reconfigure` to swap programs without reset. Repeat
with `--gates` after installing the pinned models.

## Owner checklist

- [ ] Use the public [submission-8x4 branch](https://github.com/AarushLenka/Chimaera/tree/submission-8x4).
      Record the exact candidate SHA, permalink and run URLs printed below.
      Keep the tested checkout at that revision. The [freeze checkpoint](https://github.com/AarushLenka/Chimaera/commit/c93359ad7fb6a0ebe78f86ce3668a4a226a30aea)
      identifies the first published g7b snapshot. Later software and
      documentation have their own tested revision.
- [ ] Check [Actions](https://github.com/AarushLenka/Chimaera/actions?query=branch%3Asubmission-8x4)
      for the exact head. Inspect GDS, precheck, gate tests, readiness,
      viewer, the separate shuttle release, docs, fallback, loaded and all four paired groups.
      Keep the run-specific receipts. Download the PDF and check the pinout.
- [ ] Run the [package and test instructions](verification.md). Compare
      both official artifacts as below, including the full netlist. The
      interface-only black box is kept separately in [stub](../submission/stub/).
- [ ] Include the [competition report](report.md), AI assistance section,
      [programming examples](../compiler/examples/loaded/), [test matrix](verification.md)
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
python3 scripts/check_snapshot.py --receipt "$receipts/g7b.json"
for wf in gds shuttle; do
  id=$(gh run list --repo "$repo" --event push --branch submission-8x4 --commit "$sha" \
    --json name,databaseId --jq ".[] | select(.name == \"$wf\") | .databaseId")
  test "$(gh run view "$id" --repo "$repo" --json headSha --jq .headSha)" = "$sha"
  gh run view "$id" --repo "$repo" --exit-status
  url=$(gh run view "$id" --repo "$repo" --json url --jq .url)
  gh run download "$id" --repo "$repo" -n tt_submission -D "$receipts/$wf"
  gh run download "$id" --repo "$repo" -n precheck_reports -D "$receipts/$wf-check"
  gh run download "$id" --repo "$repo" -n g7b-provenance -D "$receipts/$wf-source"
  cmp "$receipts/g7b.json" "$receipts/$wf-source/g7b.json"
  cmp info.yaml "$receipts/$wf/info.yaml"
  python3 scripts/check_precheck.py "$wf" "$receipts/$wf-check"
  python3 scripts/verify-submission-route.py --workflow-url "$url" \
    --submission-dir "$receipts/$wf/tt_submission" --expected-commit "$sha"
done
```

Each upload contains the metadata, license and documentation alongside
a `tt_submission/` directory. Its marker must equal the tested revision.
The GDS, LEF and published `.v` must agree with the
[manifest](../submission/MANIFEST.json). The generated OASIS is a
derived file. The sealed package retains its original status and source
lineage. Save subsequent run evidence separately.
