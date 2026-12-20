# Physical implementation checkpoints

The 8×4 study, ECO scripts and investigation records are kept together
here. The archived scripts and sealed manifest retain the original
`scoping/8x4/` paths. To inspect them in that layout, use the
[validated source tree](https://github.com/AarushLenka/Chimaera/tree/6f17d9f9053f28504d945f3d437dd1906c0ea7a9/scoping/8x4).
The current owner checkout keeps the unchanged g7b run under
`agent-docs/physical/runs/g7b-fanout-antenna/`. It stays outside Git.
[Verification instructions](../../docs/verification.md#package-and-publication)
cover the checks that work from a fresh clone.

The [scope study](SCOPE.md) describes the December 10 experiment. The
[installed package](../../submission/README.md) supersedes its open questions.
The 6×4 floorplan ran out of routing room. The wider grid allowed nearby
buffer placement. New antenna diodes then pushed previously clean drivers
over eight loads. The final hook checks loads before each detailed routing
pass, including reroutes after antenna repair.

| Package | Git revision | Findings per corner at limit 8 |
| --- | --- | ---: |
| 6×4 | `ee3a34f` | 428 |
| g4 | `34b4037` | 42 |
| g6 | `f103901` | 17 |
| g7b | `f2eed99` | 0 |

Use `git show f103901:submission/MANIFEST.json` to inspect an earlier
manifest without disturbing the live files. The [checks](checks/) and
[provenance](provenance/) preserve the historical scripts. The latter mirror
selected paths originally under `scoping/8x4/runs/`. Their relative paths and
one-shot guards assume the original run tree, timing libraries and container
mounts. They are evidence of the executed process. Do not run the historical
launchers against a submission checkout.

The live validation entry points are in the [project guide](../../README.md).
The full run audit also needs the retained run directory as an argument to
`python3 scripts/audit-physical-signoff.py`. Historical references to locally
generated diagnostics in the engineering logs describe the paths at the time.
