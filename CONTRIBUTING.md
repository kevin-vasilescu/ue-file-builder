# Contributing

1. Fork the repository and create a branch.
2. Install with `pip install -e . pytest`.
3. Run `pytest` and `python tools/independent_check.py` before opening a pull request.
4. Keep the package free of runtime dependencies (standard library only).
5. Test expectations must come from hand calculation, never from the code under test.
6. Use Conventional Commit messages, for example `feat(stats): add interval`.

Sample devices and data must be fictional and labeled as such. Never commit real participant data.
