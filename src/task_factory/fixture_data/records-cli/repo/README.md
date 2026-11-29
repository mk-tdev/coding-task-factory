# Records CLI development fixture

This small repository exercises a flat application layout. It is development
data, not an organizer-supplied repository.

```bash
python records.py examples/records.json
python records.py examples/records.json --category tools
python -m unittest discover -s tests -v
```

Input is a JSON array of records with `id`, `category`, and `status` fields.
The current interface optionally filters by category and preserves input order.
There are no third-party runtime dependencies.
