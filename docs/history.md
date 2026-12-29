# Replay identity history

The registry and knowledge document describe the active edition. To reconstruct old identities without modifying those files, supply the independently verified report hash and the matching claims array in its original directory.

```sh
python -B tools/history.py --report history/1.0.0/sces/releases/cci-v1-0/qualification.json 989b91bffca9de261c4ba2aea28e58f11cf64ed2ada9ab042904d8b9093a5581 --report sces/releases/cci-v1-0-1/qualification.json 06884fd543a4b3809d836ed83bc6254be88cc2abc37019f26cb7c00d916eab0e --id c-e84a2594ea0947aa997fc2b1a5ee6b0e
```

Omit the ID to enumerate the view. For later editions repeat the report argument in chronological order, starting with the initial edition and including every intervening edition. An edition must supply a complete set of active pairs plus its own changes. Authenticate the complete sequence and check the SCES reports independently. This reader checks the supplied hashes, evidence policy, selected revisions and transitions. It grants no authority for current use or publication.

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
