# Contributing

1. Open an issue describing the problem, with fictional example data.
2. Fork, branch, and add a test that fails.
3. Make the change and run:

```bash
pip install .
python -m unittest discover -s tests
```

4. Open a pull request. Keep it focused and update the docs.

Good first contributions: more recognised column names, a new importer example, a clearer message, a new rule with tests.

To preview the playground locally:

```bash
python scripts/build_site.py
python -m http.server --directory _site 8000
```
