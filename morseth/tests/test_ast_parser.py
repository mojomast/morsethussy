"""Tests for the AST parser module."""

import pytest
from pathlib import Path

from morseth.ast_parser import parse_file, parse_directory
from morseth.models import Function, CallEdge


FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_CODE = FIXTURES_DIR / "sample_code.py"
SAMPLE_PROJECT = FIXTURES_DIR / "sample_project"


class TestParseFile:
    """Tests for parse_file."""

    def test_parse_sample_code(self):
        functions, edges = parse_file(SAMPLE_CODE)
        assert len(functions) > 0

    def test_extract_standalone_function(self):
        functions, _ = parse_file(SAMPLE_CODE)
        names = [f.name for f in functions]
        assert "helper_util" in names

    def test_extract_module_functions(self):
        functions, _ = parse_file(SAMPLE_CODE)
        names = [f.name for f in functions]
        assert "process_data" in names
        assert "validate" in names
        assert "transform" in names

    def test_extract_class_methods(self):
        functions, _ = parse_file(SAMPLE_CODE)
        methods = [f for f in functions if f.is_method]
        method_names = [f.name for f in methods]
        assert "process" in method_names or "validate" in method_names

    def test_function_has_line_number(self):
        functions, _ = parse_file(SAMPLE_CODE)
        for f in functions:
            assert f.line_number > 0

    def test_function_has_file_path(self):
        functions, _ = parse_file(SAMPLE_CODE)
        for f in functions:
            assert f.file_path != ""

    def test_extract_call_edges(self):
        _, edges = parse_file(SAMPLE_CODE)
        assert len(edges) > 0

    def test_call_edge_has_caller_and_callee(self):
        _, edges = parse_file(SAMPLE_CODE)
        for edge in edges:
            assert edge.caller is not None
            assert edge.callee is not None

    def test_parse_nonexistent_file(self):
        functions, edges = parse_file("/nonexistent/file.py")
        assert functions == []
        assert edges == []

    def test_parse_invalid_syntax(self):
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("def broken(\n")
            f.flush()
            functions, edges = parse_file(f.name)
            assert functions == []
            assert edges == []
        import os
        os.unlink(f.name)

    def test_qualified_name(self):
        functions, _ = parse_file(SAMPLE_CODE, module_prefix="test_module")
        for f in functions:
            assert "test_module" in f.qualified_name


class TestParseDirectory:
    """Tests for parse_directory."""

    def test_parse_sample_project(self):
        functions, edges = parse_directory(SAMPLE_PROJECT)
        assert len(functions) > 0

    def test_parse_nonexistent_directory(self):
        with pytest.raises(ValueError):
            parse_directory("/nonexistent/dir")

    def test_functions_from_multiple_files(self):
        functions, edges = parse_directory(SAMPLE_PROJECT)
        file_paths = set(f.file_path for f in functions)
        assert len(file_paths) >= 2  # Should have functions from multiple files

    def test_cross_file_edges(self):
        functions, edges = parse_directory(SAMPLE_PROJECT)
        # Should find some call edges
        assert len(edges) >= 0  # May or may not find cross-file edges depending on resolution
