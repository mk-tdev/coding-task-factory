# Add structured Result.to_dict export

Click users need a convenient structured representation of CliRunner results for test reporting and downstream serialization workflows, while retaining exact captured bytes on demand and preserving arbitrary return and exception objects.

The repository is in `/app`.

## Required behavior

- **R1**: Add a callable Result.to_dict method with signature semantics to_dict(*, include_bytes=False). With the default, return a new plain dict containing exactly these keys: output, stdout, stderr, exit_code, return_value, and exception. The three text values must equal the corresponding existing Result properties; the remaining values must equal the values currently stored on that Result.
- **R2**: When include_bytes=True, return all default entries and additionally output_bytes, stdout_bytes, and stderr_bytes, each containing the exact bytes currently stored on the Result. No byte entry may be decoded, copied into text, reordered, or newline-normalized.
- **R3**: Every call must allocate an independent top-level dictionary. Mutating a returned dictionary must not mutate the Result or affect dictionaries returned by earlier or later calls.
- **R4**: Text entries must inherit the existing Result property behavior: decode with result.runner.charset using replacement for decoding errors, then normalize every CRLF sequence to LF. This must hold for empty streams and for both sys and fd capture results.
- **R5**: return_value and exception must be placed in the dictionary unchanged from the objects stored on the constructed Result, including None and non-JSON-serializable objects. The helper performs no serialization, validation, conversion, or exception formatting.
- **R6**: include_bytes is keyword-only and defaults to False. Values are interpreted by normal Python truth testing: truthy values include the byte keys and falsy values omit them; no new custom validation error is required.

## Compatibility

- **C1**: Preserve all existing Result constructor parameters, stored attributes, output/stdout/stderr properties, __repr__ behavior, exception and exc_info capture, return-value handling, CRLF normalization, stream ordering, and CliRunner.invoke behavior for both supported capture modes.
- **C2**: Result.to_dict must support Python 3.10 and must not require return_value or exception values to be JSON-serializable; those values are returned unchanged as the objects stored on the Result.
- **C3**: The new method must not mutate the Result or any of its stored values, and each invocation must allocate a distinct top-level dictionary.

## Examples

- Input: result.to_dict() for a Result whose stored stdout_bytes is b'out\r\n', stderr_bytes is b'err\r\n', output_bytes is b'out\r\nerr\r\n', exit_code is 0, and exception is None. Expected: A newly allocated dictionary equal to {'output': 'out\nerr\n', 'stdout': 'out\n', 'stderr': 'err\n', 'exit_code': 0, 'return_value': stored_return_value, 'exception': None}; stored_return_value is obtained from result.return_value after construction or invocation, not assumed identical to any constructor input..
- Input: result.to_dict(include_bytes=True). Expected: The default six text/status/value entries plus {'output_bytes': result.output_bytes, 'stdout_bytes': result.stdout_bytes, 'stderr_bytes': result.stderr_bytes}; the byte values are exact, with no decoding or newline normalization..
- Input: first = result.to_dict(); second = result.to_dict(). Expected: first == second but first is not second; mutating first does not add, remove, or replace entries in second and does not alter result attributes..

## Edge cases

- Captured text containing invalid bytes must decode with the runner charset using errors='replace', exactly as the existing Result text properties do.
- Captured CRLF sequences must be normalized to LF in output, stdout, and stderr, while included byte streams remain exact and unnormalized.
- Empty captured streams must appear as empty strings by default and as empty bytes when include_bytes=True.
- A None exception must be included as exception: None; a captured exception object must be returned unchanged.
- A mutable or otherwise non-serializable return_value must be returned unchanged; serialization of that object is outside this API's guarantees.
- Calling to_dict with include_bytes positionally must raise Python's normal TypeError because include_bytes is keyword-only.

## Change scope

Edit only: `src/click/testing.py`.

Implement Result.to_dict(self, *, include_bytes: bool = False) in src/click/testing.py only. Do not change tests, documentation, data, factory artifacts, graders, or any other file.
