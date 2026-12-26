# Where the two differ

What the Blood version does otherwise than the Rust one, and why. Bugs of the Rust app that were ported on purpose are here too.

## JSON

- A struct is only read from an object. serde also takes a list with the fields in their order, which nobody writes.
- Where a text has more than one fault, the Rust app names the one that comes first in it. Here a fault in the JSON itself is named before one in what it says. A key that stands twice in a struct is a failure there; here the last one counts, as in a map.
- (From the Rust app) `session.later` with an unknown command in `then` is answered with `There is no method session.later.`, since the names of all commands are in serde's words.
