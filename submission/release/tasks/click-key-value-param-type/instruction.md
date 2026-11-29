# Add a single-token KeyValue parameter type

Click users need a reusable public parameter type for parsing one command-line token into a typed key-value pair without losing additional separators in the value or adopting Tuple's two-token parsing semantics.

The repository is in `/app`.

## Required behavior

- **R1**: Add a callable public class click.types.KeyValue and export the same class object as click.KeyValue. Its constructor signature is KeyValue(key_type=str, value_type=str, separator="=", *, allow_empty_value=True). key_type and value_type accept the same Python types and ParamType instances accepted by click.types.convert_type, and the converted nested types are stored for reuse.
- **R2**: KeyValue is a composite ParamType whose arity is exactly 1. Converting a string splits it on the first occurrence only of separator, preserves all characters and whitespace on both sides, then converts the key and value through their configured Click types while passing through the original param and ctx.
- **R3**: KeyValue.convert also accepts an already supplied list or tuple containing exactly two items and converts those items directly without applying separator splitting. Any other non-string input or sequence length fails with click.BadParameter through the normal ParamType failure mechanism.
- **R4**: A missing separator or an empty key fails with click.BadParameter and a clear message identifying the malformed key-value input. An empty value is converted normally when allow_empty_value=True, including by custom value types; when allow_empty_value=False, it fails with click.BadParameter before nested value conversion. An empty separator is invalid and raises ValueError from the constructor.
- **R5**: KeyValue.get_metavar(param, ctx) returns a single-token KEY{separator}VALUE display, using the configured separator literally; the default is KEY=VALUE.
- **R6**: KeyValue.to_info_dict() returns the normal ParamType metadata plus key_type and value_type containing the respective nested types' to_info_dict() results, separator containing the configured string, and allow_empty_value containing the configured boolean.

## Compatibility

- **C1**: Existing click.Tuple construction, arity, conversion, metadata, and two-token command-line parsing behavior must remain unchanged.
- **C2**: KeyValue must behave as one value per occurrence: its arity and resulting option nargs are 1, including with defaults, prompts, environment variables, and multiple=True. Existing handling of those value sources must remain unchanged; multiple=True must produce a tuple of converted (key, value) pairs.
- **C3**: The implementation and top-level export must remain compatible with every Python version supported by this repository, including Python 3.10.

## Examples

- Input: click.KeyValue().convert("port=8080=backup", param, ctx). Expected: ("port", "8080=backup").
- Input: click.KeyValue(int, float).convert(["7", "2.5"], param, ctx). Expected: (7, 2.5).
- Input: click.KeyValue(allow_empty_value=False).convert("name=", param, ctx). Expected: click.BadParameter is raised because an empty value is forbidden..

## Edge cases

- KeyValue(separator="") raises ValueError during construction.
- Input "name=" is accepted by default and converts the empty value through value_type; with allow_empty_value=False it raises click.BadParameter.
- Input "=value" raises click.BadParameter because the key is empty, regardless of allow_empty_value.
- Input "name" raises click.BadParameter because the configured separator is absent.
- Input "name=a=b" with separator="=" splits only once and converts the value from "a=b".
- A two-item list or tuple is accepted without string splitting, but a list or tuple of any other length and every other non-string shape raises click.BadParameter.
- No whitespace is stripped implicitly from either side of string or sequence input.
- Conversion failures from either nested type remain click.BadParameter failures associated with the original parameter and context.

## Change scope

Edit only: `src/click/types.py`, `src/click/__init__.py`.

Implement the public click.types.KeyValue composite ParamType in src/click/types.py and re-export it as click.KeyValue from src/click/__init__.py. No other files may be changed.
