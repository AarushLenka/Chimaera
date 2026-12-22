# Design records

For the supported interfaces and test results, start with the
[programming guide](../docs/programming.md) and [verification matrix](../docs/verification.md).
This directory records how the design evolved.

| Question | Record |
| --- | --- |
| What does the design target? | [Specification](SPEC.md), [architecture](ARCHITECTURE.md) and [pin map](PIN_MAP.md) |
| How are programs represented? | [Language specification](DSL_SPEC.md) and [original loader proposal](PHASE5_ABI_PROPOSAL.md) |
| Why did the implementation change? | [Decision log](decisions.md) and [development log](flow.md) |
| How did the 8×4 layout close? | [Physical checkpoints and ECO scripts](physical/) and [signoff report](../docs/physical.md) |
| How was development organized? | [Implementation plan](IMPLEMENTATION.md) and [project instructions](AGENTS.md) |

The original plan, ABI proposal, October repair notes and December
scope study describe earlier checkpoints. In particular, the old
24-tile allowance and pending signoff notes predate g7b. The
[physical guide](../docs/physical.md) records the installed 32-tile result.

Both logs are append-only. Historical paths describe the checkout used
for each experiment. The [repository guide](../README.md#repository-guide)
maps the current tree.
