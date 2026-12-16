# Contributing

| Step   | How                                                                                                                                        |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Set up | `make -f infrastructure/Makefile install`, then `pre-commit install -c infrastructure/pre-commit-config.yaml`                              |
| Branch | Work on a branch and open a pull request against `main`                                                                                    |
| Check  | `bash scripts/check.sh --build` (or `make -f infrastructure/Makefile check`) must pass; CI runs the same checks on three operating systems |
| Tests  | Add a test for every behaviour you add or fix                                                                                              |
| Docs   | README tables are checked by `tests/test_docs.py`; update them when a command, setting or strategy changes                                 |

## Changing the method

The study protocol in `docs/PROTOCOL.md` was written before results were seen.

| Change               | Rule                                                                                                      |
| -------------------- | --------------------------------------------------------------------------------------------------------- |
| New strategy or test | Add it, list it under Amendments with the date and the reason, and do not reuse it to re-rank old results |
| Different parameters | Change them only through the specification file, then treat the freeze record as stale                    |
| Bug fix              | Fix it, add a regression test, and note it under Amendments if results move                               |

Files covered by the freeze hash are listed in the README. Editing them after `alphaaudit freeze` makes `alphaaudit holdout` report that the specification changed.
