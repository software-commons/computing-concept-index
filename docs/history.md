# Replay identity history

The registry and knowledge document describe the active edition. To reconstruct old identities without modifying those files, supply the independently verified report hash and the matching claims array in its original directory.

```sh
python -B tools/history.py --report history/1.0.0/sces/releases/cci-v1-0/qualification.json 989b91bffca9de261c4ba2aea28e58f11cf64ed2ada9ab042904d8b9093a5581 --report sces/releases/cci-v1-0-1/qualification.json 06884fd543a4b3809d836ed83bc6254be88cc2abc37019f26cb7c00d916eab0e --id c-e84a2594ea0947aa997fc2b1a5ee6b0e
```

Omit the ID to enumerate the view. For a complete history, repeat the report argument in chronological order, starting with the initial edition and including every intervening edition. An edition must supply a complete set of active pairs plus its own changes.

Replay checks the supplied order using each report's SCES `evaluated_at` time in whole UTC seconds (`YYYY-MM-DDTHH:MM:SSZ`). Edition names identify snapshots and must be unique. They do not determine order. If a later report declares `previous_report`, its path must be `sces/releases/<preceding-release>/qualification.json` and its SHA-256 must match the immediately preceding report. Archive directory prefixes are local to the reader. A matching link can resolve a tie within one second. Replay rejects an unresolved tie or a decreasing time.

The [initial candidate](verification.md#historical-replay) never landed on main, so 1.0.1 has no link to 1.0.0. Their distinct evaluation times establish the order for replay. A single snapshot can still be read on its own. A predecessor named by the first report must lie outside the sequence. The reader cannot verify an external predecessor or detect every omission. Authenticate the complete sequence and check the SCES reports independently. The hash, order, evidence policy, selected revision and transition checks grant no authority for current use or publication.

A change is a selected claim with predicate `lineage`. Its value is a JSON string containing `change`, `before` and `after`. The last two fields are lists of IDs. Subject to fresh SCES review, a future edition can use these transition shapes.

| Change | Before | After |
|---|---|---|
| rename | One active ID | The same ID with a changed label |
| replace | One active ID | One new ID |
| split | One active ID | Two or more new IDs |
| merge | Two or more active IDs | One new ID |
| retire | One active ID | Empty list |

The last active definition and aliases remain available on a retired ID. Each endpoint records the event, its claim revision and edition. No successor is selected for the reader. A retired ID cannot be allocated again. New endpoints are fresh, so a transition cannot lead back into earlier history. Alias-only revisions can be replayed by stopping at the corresponding earlier snapshot.

This interface reads the original SCES-1.0 single-array layout. A new publication containing lineage claims also requires an explicitly reviewed projection and operation edition before release. Current transition tests use only synthetic events.
