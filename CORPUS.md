# The corpus manifest

[`corpus.json`](corpus.json) is the machine-readable record of
every published edition of every book in this series, and of each
edition's status. It exists because the program's endgame trains
a model on this series, and that training set must be defined by
a file a program can read and a test can enforce — not by prose
someone has to remember to consult. The statuses and the defects
behind them are established in [`DEFECTS.md`](DEFECTS.md) and in
the README's proof-of-works entries; the manifest carries that
record in structured form, with each entry's notes field stating
the edition's standing, its recorded defects included.

## Statuses

- **current** — the edition of record for its book: the edition
  the library serves, and the only edition of that book eligible
  as training text. Each book has exactly one current edition.
- **superseded** — an earlier edition replaced by a corrected
  edition. It stands unchanged in the release history as defect
  evidence; its text is not corpus text.
- **excluded** — an edition barred from the corpus outright for
  a disqualifying defect, whether or not a corrected edition
  exists. It stands in the release history as defect evidence
  only; never training text.

## The training corpus

The `training_eligible` flag on each entry is derived from its
status: it is true exactly when the status is `current`. The
training corpus for any model built on this series is exactly
the set of editions whose `training_eligible` flag is true —
no other edition's text is training text, whatever its release
history.

## Keeping it current

When a new edition of a book publishes, its release commit adds
the edition's entry to `corpus.json` and, in the same commit,
moves the previous current edition's entry to `superseded` (or
records why the new edition does not supersede it). When a new
book publishes, its first edition gets an entry the same way.
`tests/test_corpus_manifest.py` enforces this: the suite fails
if a book directory under `books/` or a book folder in the
reader library under `docs/` has no manifest entry, if a book
has other than exactly one current edition, if a release tag
has no entry, or if any entry's `training_eligible` flag
disagrees with its status.

## The editions, as recorded

| Book | Genre | Edition | Status | Training-eligible |
| --- | --- | --- | --- | --- |
| The Porch Light | memoir | v0.1.0 | current | yes |
| The Cold Room | biography | v0.2.0 | superseded by v0.2.1 | no |
| The Cold Room | biography | v0.2.1 | current | yes |
| The Keeping Book | family history | v0.3.0 | superseded by v0.3.1 | no |
| The Keeping Book | family history | v0.3.1 | current | yes |
| The Keeping Table | cookbook | v0.4.0 | current | yes |
| The Day Book | short story collection | v0.5.0 | current | yes |
| The Kept Hours | devotional | v0.6.0 | excluded | no |
| The Kept Hours | devotional | v0.6.1 | current | yes |

Two current editions carry recorded defects their entries state
rather than flatten: The Day Book (v0.5.0) does not clear the
subject-gender audit at zero (1 definite and 2 probable
instances), and The Kept Hours (v0.6.1) still fails the refrain
development check and carries the V17 wording instances. Both
remain the editions of record for their books until a corrected
edition supersedes them.
