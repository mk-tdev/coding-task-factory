"""Parse and format comma-separated rows."""

import csv
from io import StringIO


def decode(text):
    return list(csv.reader(StringIO(text)))


def encode(rows):
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerows(rows)
    return stream.getvalue()
