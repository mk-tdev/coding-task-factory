# Add a typed delimiter-separated list parameter type

Click users need a reusable parameter type that parses one command-line token into a tuple of typed, delimiter-separated items while continuing to compose with Click's established option, grouping, and environment-value machinery.

The repository is in `/app`.

## Required behavior

- **R1**: Add a public click.types.DelimitedList class with constructor DelimitedList(item_type=str, delimiter=",", strip=True, allow_empty=False). Resolve item_type through click.types.convert_type and store the resolved ParamType plus the configured delimiter, strip, and allow_empty values. delimiter must be a non-empty string; delimiter="" raises ValueError during construction.
- **R2**: DelimitedList.convert(value, param, ctx) returns a tuple. For string value, split on the configured delimiter. For a non-string sequence, consume its existing elements without splitting. If value is neither a string nor a non-string sequence, fail with click.BadParameter. When strip=True, strip each string field before validation and conversion; when False, preserve field text. Convert every resulting element through the resolved item ParamType while forwarding the same param and ctx objects.
- **R3**: After optional stripping and before item conversion, reject every empty string field when allow_empty=False by raising click.BadParameter with a message that clearly identifies an empty item as invalid. When allow_empty=True, pass empty strings to the item ParamType unchanged and propagate that type's normal result or BadParameter.
- **R4**: DelimitedList.get_metavar(param, ctx) returns a metavar that visibly describes repeated item values separated by the configured delimiter and derives the item label from the resolved item type's get_metavar result, falling back to its uppercase name. DelimitedList.to_info_dict() includes normal ParamType metadata plus the resolved item type's to_info_dict result, delimiter, strip, and allow_empty.
- **R5**: DelimitedList must not override split_envvar_value to split on its inner delimiter. Environment text such as "a,b" supplied for one ordinary option remains one outer value and is converted to ("a", "b"); existing Parameter behavior remains responsible for outer splitting when multiple=True or nargs differs from 1.
- **R6**: Export the class from src/click/__init__.py so click.DelimitedList is present, callable, and is the same class object as click.types.DelimitedList.

## Compatibility

- **C1**: Existing ParamType, Tuple, multiple, nargs, defaults, prompts, shell completion, and environment-variable behavior must remain unchanged. DelimitedList must compose with the existing outer multiple/nargs machinery rather than replacing its grouping or repetition rules.
- **C2**: The implementation must support Python 3.10 and later; do not rely on runtime-only typing features introduced after Python 3.10.
- **C3**: Existing public imports remain compatible, and the new class is additionally available as click.DelimitedList without changing existing exports.

## Examples

- Input: click.DelimitedList().convert(" a, b ", None, None). Expected: ("a", "b").
- Input: click.DelimitedList(int).convert(["1", 2, "3"], None, None). Expected: (1, 2, 3).
- Input: click.DelimitedList(int).convert("1,,3", None, None). Expected: raises click.BadParameter because the middle field is empty.
- Input: click.DelimitedList(allow_empty=True).convert("a,,b", None, None). Expected: ("a", "", "b").

## Edge cases

- Constructing DelimitedList with delimiter="" raises ValueError immediately.
- With strip=True, whitespace is removed from each split field before item conversion; with strip=False, field text is passed unchanged.
- An empty field includes leading, trailing, and adjacent-delimiter fields, such as ",a", "a,", and "a,,b".
- With allow_empty=False, any empty field raises click.BadParameter with a clear message; with allow_empty=True, the empty string is forwarded to item_type and that type determines whether conversion succeeds.
- Non-string sequence input is not split, even if an element contains the delimiter; its elements are converted in sequence order.
- A plain string is one outer parameter token. DelimitedList splits only that token; existing multiple and nargs processing still controls how many outer tokens or groups are accepted.
- The default item_type is str, delimiter is ",", strip is True, and allow_empty is False.

## Change scope

Edit only: `src/click/types.py`, `src/click/__init__.py`.

Implement DelimitedList only in src/click/types.py and export it from src/click/__init__.py. Do not modify tests, documentation, data, factory artifacts, graders, or any other files.
