# Release tests

Run from the candidate root using Python 3.9 or newer and the standard library:

```sh
python3 -B tests/check_release.py
python3 -B -m unittest discover -s tests -v
```

Add `--git` to the first command in a Git checkout to verify the clean candidate history. That local check expects the candidate's single root commit. The archive check works without Git metadata. Both checks enforce the release and rights inventory, file hashes, valid references and Skill document structure. The targeted scanner covers common credentials, private locators and restricted file patterns. Read the rule and locator to investigate any match. Scanner coverage and manifest integrity answer a limited question about the packaged files.

The workshop fixture tests the coherence of the public walkthrough. An author can inspect the source timing, family duplication, reversal, invariance and missing evidence controls. The expected answers are exposed from the outset. Native Skill discovery, explicit native dispatch, model behavior, engineering outcomes and production performance are `NOT_RUN`.
