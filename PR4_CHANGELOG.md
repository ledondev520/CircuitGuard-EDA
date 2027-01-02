# CircuitGuard-EDA PR4 follow-up changelog

PR4 is a small follow-up to the merged PR3 release. It keeps the release
offline and deterministic while addressing three review follow-ups.

- The Ethernet thermal fixture now names its four-line SOT-23-6 ESD array as
  `USBLC6-4SC6`, with an explicit datasheet-verification boundary. The fixture
  still does not claim a verified LCSC listing or production approval.
- The parser numeric contract removes a duplicate `power_rating_w` entry.
- The `.eext` bridge no longer turns blank strings, nulls or whitespace-only
  numeric fields into zero during import. A regression test covers the blank
  field path.

All changes are deterministic local checks. No board was fabricated, powered,
EMC-tested or imported into the desktop editor, and no procurement or external
submission is implied by the fixture metadata.
