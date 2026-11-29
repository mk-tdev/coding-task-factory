from task_factory.generation import TestMapping as MappingContract


def test_module_qualified_unittest_ids_match_the_execution_driver_boundary():
    mapping = MappingContract(requirement="C1", test_ids=[
        "test.test_api.Test_AppDir.test_helpers", "package.module.Other.test_value"])
    assert mapping.test_ids == ["Test_AppDir.test_helpers", "Other.test_value"]


def test_canonical_ids_are_stable_and_classes_are_not_discarded():
    mapping = MappingContract(requirement="R1", test_ids=["First.test_same", "Second.test_same"])
    assert mapping.test_ids == ["First.test_same", "Second.test_same"]
