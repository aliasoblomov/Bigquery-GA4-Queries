# Contributing

For a query issue, share the path, a short date range, a redacted schema or synthetic fixture, and the expected and actual output. Describe the data grain and how older or incomplete GA4 exports affect the result. For new examples, use placeholder table names, document required fields and permissions, and make date bounds explicit.

Run `python -m pip install -r requirements-test.txt` and `python -m unittest discover -s tests -v`. The tests parse GoogleSQL with SQLGlot and execute translated SQL against a synthetic DuckDB fixture. For a live check, run the changed query against an authorized GA4 dataset using a small date range. Dry-run where supported and record the job location and a redacted result.

Include the source, license and existing attribution for any adapted material.
