"""Tests for cg_integration module exports (__init__.py).

Verifies that all public symbols are importable from the top-level package.
"""

from cg_integration import (
    CGHttpClient,
    CGManager,
    RelationContext,
    cgr3_query_kg,
    find_kg_precedents,
    get_decision_trail,
    get_manager,
    ingest_conversation,
    ingest_document,
    query_kg,
    track_decision,
)


class TestModuleExports:
    """Verify all expected symbols are exported via __all__."""

    def test_all_exports_present(self):
        import cg_integration

        expected = [
            "CGHttpClient",
            "CGManager",
            "RelationContext",
            "cgr3_query_kg",
            "find_kg_precedents",
            "get_decision_trail",
            "get_manager",
            "ingest_conversation",
            "ingest_document",
            "query_kg",
            "track_decision",
        ]
        for name in expected:
            assert name in cg_integration.__all__, f"{name} missing from __all__"
            assert hasattr(cg_integration, name), f"{name} not importable"

    def test_classes_are_types(self):
        assert isinstance(CGHttpClient, type)
        assert isinstance(CGManager, type)
        assert isinstance(RelationContext, type)

    def test_functions_are_callable(self):
        assert callable(cgr3_query_kg)
        assert callable(find_kg_precedents)
        assert callable(get_decision_trail)
        assert callable(get_manager)
        assert callable(ingest_conversation)
        assert callable(ingest_document)
        assert callable(query_kg)
        assert callable(track_decision)
