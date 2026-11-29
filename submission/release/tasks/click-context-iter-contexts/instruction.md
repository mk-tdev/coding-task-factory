# Add snapshot iteration over Context ancestry

Click extension authors need a public, side-effect-free way to inspect the current Context and all of its ancestors in either direction without manually traversing parent links.

The repository is in `/app`.

## Required behavior

- **R1**: Add a callable public method Context.iter_contexts with the keyword-only signature iter_contexts(*, root_first=False), returning an iterator over Context objects.
- **R2**: With root_first omitted or False, the iterator must yield self first, then each successive parent, ending at the root; self and every parent must appear exactly once.
- **R3**: With root_first=True, the iterator must yield the same captured objects exactly once in reverse order, from the root through descendants to self.
- **R4**: The complete parent chain must be captured when iter_contexts is called, so mutations to parent attributes after the call do not affect the returned iterator.
- **R5**: iter_contexts must return the actual stored Context objects, including subclass instances, without copying, wrapping, entering, closing, or mutating any context.

## Compatibility

- **C1**: Context construction and parent-link semantics must remain unchanged, including inheritance of parent settings and preservation of the exact parent Context or subclass instance supplied to the constructor.
- **C2**: Existing Context.find_root(), Context.command_path, context-stack entry and exit, scope handling, and cleanup behavior must remain unchanged.
- **C3**: Context.to_info_dict() and all other existing information-dictionary schemas must remain unchanged; iter_contexts must not add fields to them.
- **C4**: The implementation must support Python 3.10 and follow the repository's current typing style, including postponed annotations and collections.abc iterator annotations.

## Examples

- Input: root = click.Context(click.Command("root")); child = click.Context(click.Command("child"), parent=root); leaf = click.Context(click.Command("leaf"), parent=child). Expected: list(leaf.iter_contexts()) == [leaf, child, root] and list(leaf.iter_contexts(root_first=True)) == [root, child, leaf], where root, child, and leaf are the actual Context objects stored after construction..
- Input: root = click.Context(click.Command("root")). Expected: Both list(root.iter_contexts()) and list(root.iter_contexts(root_first=True)) equal [root]..
- Input: original_root = click.Context(click.Command("root")); leaf = click.Context(click.Command("leaf"), parent=original_root); pending = leaf.iter_contexts(); leaf.parent = click.Context(click.Command("replacement")). Expected: list(pending) remains [leaf, original_root], using the actual stored objects, even after leaf.parent is reassigned before pending is consumed..

## Edge cases

- A root context has no parent and therefore yields only itself in either order.
- Each object in the chain is yielded exactly once, including Context subclass instances without conversion or replacement.
- The ancestry snapshot is determined when iter_contexts is called, before the returned iterator is consumed; later reassignment of a context's parent must not change that iterator's contents.
- Calling or consuming the iterator must not push contexts onto the active stack, increment context depth, invoke cleanup callbacks, close resources, or alter parent links.

## Change scope

Edit only: `src/click/core.py`.

Modify only src/click/core.py to add the public Context.iter_contexts(*, root_first=False) method with the specified snapshot, ordering, typing, and side-effect-free behavior. Do not change tests, documentation, data, factory artifacts, graders, or any other files.
