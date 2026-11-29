# Add general multi-column table rendering to HelpFormatter

Click extension authors need a reusable HelpFormatter API for aligned, ANSI-aware multi-column help tables whose final column wraps cleanly without changing existing help output.

The repository is in `/app`.

## Required behavior

- **R1**: R1: Add a callable public method HelpFormatter.write_table(headers, rows, *, col_spacing=2). It accepts headers and rows as arbitrary iterables, converts every header and body cell with str, and writes through self.write so output is returned by getvalue and composes with section and indentation. Map to feature_checks.py::test_write_table_api_and_string_conversion.
- **R2**: R2: Materialize the outer rows iterable exactly once and each row iterable exactly once. Every row must have exactly the same number of cells as the materialized headers. Validate the complete table before writing anything. On mismatch, raise ValueError with a message containing the offending zero-based row index plus the expected and actual column counts. Map to feature_checks.py::test_write_table_one_shot_iterables and feature_checks.py::test_write_table_rejects_mismatched_row.
- **R3**: R3: An empty header iterable produces no output and returns without consuming rows. With non-empty headers and no body rows, render the headers as the sole table row and terminate it with a newline. Map to feature_checks.py::test_write_table_empty_headers and feature_checks.py::test_write_table_headers_without_rows.
- **R4**: R4: Determine each non-final column width from the maximum visible width of its header and body cells using Click's ANSI-aware term_len semantics. Separate adjacent columns by exactly col_spacing spaces, honor current_indent at the start of every physical line, preserve ANSI sequences in output, and align values independently of styling bytes. Reject negative col_spacing with ValueError before writing output; zero is valid. Map to feature_checks.py::test_write_table_ansi_alignment and feature_checks.py::test_write_table_column_spacing.
- **R5**: R5: Keep every non-final cell on one physical line. Wrap the final column with existing wrap_text behavior to max(1, formatter.width - current_indent - sum(non-final visible widths) - col_spacing * (column_count - 1)). Render the header through the same layout. Continuation lines must begin with current_indent plus blank padding for all preceding columns and separators, placing continued text directly beneath the first character of the final column. Preserve leading whitespace and interior content; only trailing whitespace removed by existing wrap_text behavior is permitted to differ. For a one-column table, the column uses max(1, formatter.width - current_indent). Map to feature_checks.py::test_write_table_wraps_last_column and feature_checks.py::test_write_table_single_column.

## Compatibility

- **C1**: C1: Existing HelpFormatter.write_dl behavior and output remain byte-for-byte unchanged when write_table is not called. Map to tests/test_formatting.py::test_basic_functionality and feature_checks.py::test_write_dl_compatibility.
- **C2**: C2: Existing usage rendering and wrapping remain unchanged, including empty arguments, custom or ANSI-styled prefixes, long program names, and current indentation. Map to tests/test_formatting.py::test_write_usage_styled_prefix_keeps_options_on_one_line, tests/test_formatting.py::test_help_formatter_write_usage_without_args_styled_prefix, and feature_checks.py::test_usage_rendering_compatibility.
- **C3**: C3: Existing paragraph preservation and ANSI-aware visible-width wrapping remain unchanged. Map to tests/test_formatting.py::test_help_formatter_write_text and feature_checks.py::test_wrap_text_compatibility.
- **C4**: C4: HelpFormatter subclasses continue to inherit and use write_table through the existing write buffer API; write_table must call self.write rather than replacing the buffer or bypassing formatter overrides. Existing public constructor defaults and Python 3.10 compatibility are preserved. Map to feature_checks.py::test_write_table_subclass_write_override.

## Examples

- Input: formatter.write_table(["Name", "Description"], [["one", "a value that wraps"]]). Expected: "  Name  Description\n  one   a value that\n        wraps\n" when current_indent is 2 and the available width causes the final cell to wrap; continuation text begins in the same column as "a"..
- Input: formatter.write_table(["Name", "Description"], []). Expected: Writes exactly "Name  Description\n"..
- Input: formatter.write_table(["A", "B"], [("x", "y"), ("z",)]). Expected: Raises ValueError whose message identifies zero-based row index 1 and states that 1 column was received while 2 were expected; formatter output remains unchanged..
- Input: formatter.write_table([], rows_generator). Expected: Writes nothing and does not advance the rows generator..

## Edge cases

- headers is empty: produce no output and do not consume rows.
- rows is empty: render the header row followed by a newline.
- A row with too few or too many cells raises ValueError before any table output is written.
- rows and individual rows may be one-shot generators; each must be consumed no more than once.
- ANSI CSI sequences in headers or cells have zero display width for alignment but remain present in output.
- A last-column cell may contain leading or interior whitespace; it is preserved subject only to existing wrap_text trailing-whitespace behavior.
- If fixed columns and spacing leave no positive width for the final column, use a one-character final-column wrapping width; fixed columns remain unwrapped and the physical line may exceed formatter.width.

## Change scope

Edit only: `src/click/formatting.py`.

Implement HelpFormatter.write_table(headers, rows, *, col_spacing=2) in src/click/formatting.py only. Add no tests, documentation, data, factory artifacts, graders, reference solutions, or alternative implementations.
