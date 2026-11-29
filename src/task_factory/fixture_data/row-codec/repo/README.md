# Row codec development fixture

This dependency-free library uses a src layout and a `checks` test directory.
It is development data, not an organizer-supplied repository.

Public interfaces are `rowcodec.decode(text)` and `rowcodec.encode(rows)`.
They read/write comma-separated rows, preserve quoted content and empty cells,
and use a newline after each encoded row. Empty input produces an empty result.

```bash
python -m unittest discover -s checks -v
```
