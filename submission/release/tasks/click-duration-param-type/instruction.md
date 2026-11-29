# Add a human-readable Duration parameter type

Click users need a built-in parameter type that parses compact compound durations into either datetime.timedelta objects or floating-point seconds while integrating with Click metadata, prompts, and error reporting.

The repository is in `/app`.

## Required behavior

- **R1**: Add a public class Duration derived from ParamType. Its constructor is keyword-only with signature Duration(*, output="timedelta", allow_negative=False). output accepts only "timedelta" or "seconds"; every other value, including values of other types, raises ValueError during construction. allow_negative controls whether negative values are accepted and defaults to False.
- **R2**: For string input, parse one or more adjacent components, each consisting of an ASCII decimal number immediately followed by one of the case-insensitive units d, h, m, s, or ms. A decimal is digits with an optional fractional part, or a leading decimal point followed by digits. Parse ms as a distinct unit before m, permit components and repeated units in any order, and sum them using d=86400, h=3600, m=60, s=1, and ms=0.001 seconds. The entire string must match this grammar; whitespace, signs within components, missing units, unknown units, malformed numbers, and unconsumed text raise click.BadParameter.
- **R3**: Permit exactly one leading '-' only when allow_negative=True, applying it to the complete summed duration. A leading '+', repeated signs, or embedded signs are always invalid. When allow_negative=False, reject negative strings, negative datetime.timedelta inputs, and negative float inputs with click.BadParameter; zero remains valid.
- **R4**: When output="timedelta", return datetime.timedelta representing the summed components. An existing datetime.timedelta input is already converted: if its sign is allowed, return that exact stored object unchanged. Other non-string inputs, including floats, are invalid in this mode.
- **R5**: When output="seconds", return total seconds as float. Parsed strings and datetime.timedelta inputs are converted to float seconds. An existing float input is accepted only when finite and sign-allowed, and must be returned unchanged to make repeated prompt conversion idempotent. Non-finite floats and all other non-string input types are invalid. String inputs never gain a unitless shortcut, even if they look like floats.
- **R6**: Reject every conversion whose component arithmetic or final result is non-finite or cannot be represented by the requested output. Such failures must raise click.BadParameter rather than leaking OverflowError, ValueError, or another arithmetic exception.
- **R7**: Duration metadata must describe its public configuration. name is "duration". to_info_dict() returns the normal ParamType fields plus units=("d", "h", "m", "s", "ms"), output equal to the configured mode, and allow_negative equal to the configured boolean. get_metavar(param, ctx) returns "[d|h|m|s|ms; output=<mode>; negative=<yes|no>]", substituting the configured output and using yes only when allow_negative=True.
- **R8**: Duration must have a stable representation: repr(Duration()) is "Duration(output='timedelta', allow_negative=False)", with the configured values substituted for non-default instances.

## Compatibility

- **C1**: Duration must support Python 3.10 and must be publicly importable as both click.Duration and click.types.Duration. Importing click must preserve Click's light-import behavior: it must not import math as a side effect.
- **C2**: Existing DateTime, numeric parameter types, IntRange, FloatRange, convert_type inference, default processing, prompts, and environment-variable handling must retain their existing behavior. Duration must not be inferred automatically from defaults; it is used only when explicitly selected.
- **C3**: Duration must follow the existing ParamType protocol: calling it with None returns None, conversion failures raise click.BadParameter through ParamType.fail with the supplied parameter and context, and successful conversion must remain safe when Click's prompt pipeline converts an already-converted value again.

## Examples

- Input: click.Duration().convert("1h30m", None, None). Expected: datetime.timedelta(seconds=5400).
- Input: click.Duration(output="seconds").convert("250ms", None, None). Expected: 0.25.
- Input: click.Duration().convert("-1s", None, None). Expected: click.BadParameter is raised because negative durations are disabled by default..

## Edge cases

- Duration().convert("2s1d3h4m", None, None) returns datetime.timedelta(seconds=97442), demonstrating order-independent compound summation.
- Duration(output="seconds").convert("1h30m250ms", None, None) returns 5400.25 as a float.
- Duration().convert("2.5s", None, None) returns datetime.timedelta(seconds=2.5), while Duration(output="seconds").convert("250ms", None, None) returns 0.25.
- With allow_negative=True, "-1h30m" represents the negation of the complete sum and returns -5400.0 in seconds mode; embedded or repeated signs such as "1h-30m", "--1s", and "+1s" are invalid.
- Empty strings, whitespace, surrounding or embedded whitespace, bare numbers such as "10", unknown units such as "1w", malformed decimals, non-finite spellings such as "NaNs" or "infs", and any trailing or otherwise unconsumed text are invalid.
- Repeated units are valid components and are added, so "1s500ms2s" returns 3.5 in seconds mode.
- In timedelta mode, if td is an existing datetime.timedelta then Duration().convert(td, None, None) is td. In seconds mode, an existing finite float such as value = 1.25 passes through such that Duration(output="seconds").convert(value, None, None) is value; positive and negative infinity and NaN are invalid.
- A datetime.timedelta supplied to seconds mode is converted with total_seconds() and returned as a finite float; negative timedeltas require allow_negative=True.

## Change scope

Edit only: `src/click/types.py`, `src/click/__init__.py`.

Implement the Duration ParamType and its top-level export by changing only src/click/types.py and src/click/__init__.py. Do not change tests, documentation, data, factory artifacts, graders, or any other files.
