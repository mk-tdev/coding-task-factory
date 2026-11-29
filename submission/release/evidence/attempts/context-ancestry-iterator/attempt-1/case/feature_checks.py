import inspect
from collections.abc import Iterator

import pytest

import click


def _context(name, *, parent=None, cls=click.Context, **kwargs):
    return cls(click.Command(name), parent=parent, info_name=name, **kwargs)


def _iter_contexts_method():
    method = getattr(click.Context, "iter_contexts", None)
    assert callable(method), "click.Context.iter_contexts must be a public callable"
    return method


def test_iter_contexts_is_callable_keyword_only_and_returns_iterator():
    method = _iter_contexts_method()
    signature = inspect.signature(method)
    parameters = list(signature.parameters.values())

    assert [parameter.name for parameter in parameters] == ["self", "root_first"]
    assert parameters[1].kind is inspect.Parameter.KEYWORD_ONLY
    assert parameters[1].default is False

    root = _context("root")
    pending = method(root)
    assert isinstance(pending, Iterator)
    assert list(pending) == [root]

    with pytest.raises(TypeError):
        method(root, True)


def test_iter_contexts_yields_leaf_to_root_once():
    method = _iter_contexts_method()
    root = _context("root")
    child = _context("child", parent=root)
    leaf = _context("leaf", parent=child)

    contexts = list(method(leaf))

    assert contexts == [leaf, child, root]
    assert len({id(context) for context in contexts}) == 3


def test_iter_contexts_root_first_yields_reverse_chain_once():
    method = _iter_contexts_method()
    root = _context("root")
    child = _context("child", parent=root)
    leaf = _context("leaf", parent=child)

    contexts = list(method(leaf, root_first=True))

    assert contexts == [root, child, leaf]
    assert len({id(context) for context in contexts}) == 3


def test_iter_contexts_on_root_yields_only_itself():
    method = _iter_contexts_method()
    root = _context("root")

    assert list(method(root)) == [root]
    assert list(method(root, root_first=True)) == [root]


def test_iter_contexts_captures_complete_chain_at_call_time():
    method = _iter_contexts_method()
    original_root = _context("original-root")
    child = _context("child", parent=original_root)
    leaf = _context("leaf", parent=child)

    pending = method(leaf)

    replacement_root = _context("replacement-root")
    replacement_parent = _context("replacement-parent", parent=replacement_root)
    leaf.parent = replacement_parent
    child.parent = replacement_root

    assert list(pending) == [leaf, child, original_root]


def test_iter_contexts_root_first_captures_complete_chain_at_call_time():
    method = _iter_contexts_method()
    original_root = _context("original-root")
    child = _context("child", parent=original_root)
    leaf = _context("leaf", parent=child)

    pending = method(leaf, root_first=True)

    replacement_root = _context("replacement-root")
    replacement_parent = _context("replacement-parent", parent=replacement_root)
    leaf.parent = replacement_parent
    child.parent = replacement_root

    assert list(pending) == [original_root, child, leaf]


def test_iter_contexts_preserves_identity_and_has_no_context_lifecycle_effects():
    method = _iter_contexts_method()

    class CustomContext(click.Context):
        pass

    closed = []
    root = _context("root", cls=CustomContext)
    child = _context("child", parent=root)
    leaf = _context("leaf", parent=child, cls=CustomContext)
    root.call_on_close(lambda: closed.append("root"))
    child.call_on_close(lambda: closed.append("child"))
    leaf.call_on_close(lambda: closed.append("leaf"))

    original_parents = (root.parent, child.parent, leaf.parent)
    original_depths = (root._depth, child._depth, leaf._depth)
    assert click.get_current_context(silent=True) is None

    pending = method(leaf)
    assert (root._depth, child._depth, leaf._depth) == original_depths
    assert (root.parent, child.parent, leaf.parent) == original_parents
    assert closed == []
    assert click.get_current_context(silent=True) is None

    contexts = list(pending)
    assert contexts[0] is leaf
    assert contexts[1] is child
    assert contexts[2] is root
    assert isinstance(contexts[0], CustomContext)
    assert isinstance(contexts[2], CustomContext)
    assert (root._depth, child._depth, leaf._depth) == original_depths
    assert (root.parent, child.parent, leaf.parent) == original_parents
    assert closed == []
    assert click.get_current_context(silent=True) is None


def test_context_parent_identity_and_setting_inheritance_are_unchanged():
    _iter_contexts_method()

    class ParentContext(click.Context):
        pass

    help_names = ["-h", "--help"]
    root = _context(
        "root",
        cls=ParentContext,
        terminal_width=101,
        max_content_width=88,
        help_option_names=help_names,
        token_normalize_func=str.lower,
        color=True,
        show_default=True,
        auto_envvar_prefix="my-app",
    )
    child = _context("child-name", parent=root)

    assert child.parent is root
    assert child.terminal_width == 101
    assert child.max_content_width == 88
    assert child.help_option_names is help_names
    assert child.token_normalize_func is str.lower
    assert child.color is True
    assert child.show_default is True
    assert child.auto_envvar_prefix == "MY_APP_CHILD_NAME"
    assert child.find_root() is root
    assert child.command_path == "root child-name"


def test_iter_contexts_does_not_change_context_info_schema():
    method = _iter_contexts_method()
    root = _context("root")
    child = _context("child", parent=root)

    before = child.to_info_dict()
    assert list(method(child)) == [child, root]
    after = child.to_info_dict()

    expected_keys = {
        "command",
        "info_name",
        "allow_extra_args",
        "allow_interspersed_args",
        "ignore_unknown_options",
        "auto_envvar_prefix",
    }
    assert before == after
    assert set(after) == expected_keys
    assert "iter_contexts" not in after
