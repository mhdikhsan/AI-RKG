# Risk patterns

A risk pattern is an arrangement of system components, usage contexts, or both, that occurs in reported incidents together with a risk.

## How they are made

1. **Describe.** A language model describes the AI system of each incident report: elements, connections, contexts, risks. It does this three times.
2. **Integrate.** If at least two descriptions agree, a rule keeps one of them. If not, a second model picks the best-supported one.
3. **Align.** The descriptions are expressed in the terms of AIRISP.
4. **Mine.** The arrangement of every described system is a candidate pattern. All systems that contain it are its evidence.
5. **Count.** Support, share and lift are computed for each pattern and risk.
6. **Write.** Each pattern–risk pair becomes a `RiskPattern` and a SHACL shape that detects it.

Only steps 1 to 3 use language models. Commands and settings: [KG construction](../profile_kg/docs/kg_construction.md).

## Types

| Identifier | Requires |
| --- | --- |
| `AR-` | an architecture: elements and their connections |
| `AP-` | application contexts, such as a domain or a task |
| `CO-` | both |

A system contains a pattern when it has all its elements, connections and context values. A more specific class or a narrower context value also counts.

## Numbers of a pattern

| Number | Meaning |
| --- | --- |
| Support | incidents whose system contains the pattern |
| Reporting incidents | those of them that report the risk (`prov:wasDerivedFrom`) |
| Share | reporting incidents divided by support |
| Lift | share divided by the risk's share among all incidents; above 1, the risk is reported more often with this pattern than in general |

A pattern is **specific** for a risk when its lift is at least 3 and at least 3 incidents report the risk.

## Limits

- Reports are written for the public and rarely describe an architecture in detail.
- Patterns cover what gets reported: harm from deployed systems.
- Many patterns rest on few incidents. Check the reporting incidents and the lift before you use one.
- A pattern shows where a risk was reported. It does not show that the arrangement causes the risk.
