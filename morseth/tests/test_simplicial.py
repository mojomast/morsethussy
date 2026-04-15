"""Tests for the simplicial complex module."""

import pytest
from morseth.models import Function, CallEdge, Simplex
from morseth.simplicial import (
    SimplicialComplex,
    build_complex,
    get_filtered_complex,
)


def make_functions(names: list[str], file_path: str = "test.py", module: str = "mod") -> list[Function]:
    """Helper to create Function objects from names."""
    return [
        Function(name=name, file_path=file_path, line_number=i + 1, module=module)
        for i, name in enumerate(names)
    ]


def make_edge(caller_name: str, callee_name: str, functions: list[Function],
              coupling: float = 1.0) -> CallEdge:
    """Helper to create a CallEdge between named functions."""
    caller = next(f for f in functions if f.name == caller_name)
    callee = next(f for f in functions if f.name == callee_name)
    return CallEdge(caller=caller, callee=callee, coupling_strength=coupling)


class TestSimplicialComplex:
    """Tests for the SimplicialComplex class."""

    def test_empty_complex(self):
        c = SimplicialComplex()
        assert c.dimension == -1
        assert c.num_simplices() == 0
        assert len(c.vertices) == 0

    def test_add_vertex(self):
        c = SimplicialComplex()
        c.add_simplex(Simplex(vertices=frozenset({"v1"}), dimension=0))
        assert c.dimension == 0
        assert c.num_simplices(0) == 1
        assert "v1" in c.vertices

    def test_add_edge(self):
        c = SimplicialComplex()
        c.add_simplex(Simplex(vertices=frozenset({"v1"}), dimension=0))
        c.add_simplex(Simplex(vertices=frozenset({"v2"}), dimension=0))
        c.add_simplex(Simplex(vertices=frozenset({"v1", "v2"}), dimension=1))
        assert c.dimension == 1
        assert c.num_simplices(1) == 1

    def test_get_simplices_by_dimension(self):
        c = SimplicialComplex()
        c.add_simplex(Simplex(vertices=frozenset({"v1"}), dimension=0))
        c.add_simplex(Simplex(vertices=frozenset({"v2"}), dimension=0))
        c.add_simplex(Simplex(vertices=frozenset({"v1", "v2"}), dimension=1))
        assert len(c.get_simplices(0)) == 2
        assert len(c.get_simplices(1)) == 1
        assert len(c.get_simplices(2)) == 0

    def test_sorted_simplices(self):
        c = SimplicialComplex()
        c.add_simplex(Simplex(vertices=frozenset({"v1", "v2"}), dimension=1, filtration_value=0.5))
        c.add_simplex(Simplex(vertices=frozenset({"v1"}), dimension=0, filtration_value=0.0))
        c.add_simplex(Simplex(vertices=frozenset({"v2"}), dimension=0, filtration_value=0.0))
        sorted_s = c.get_all_simplices_sorted()
        assert sorted_s[0].filtration_value <= sorted_s[1].filtration_value


class TestBuildComplex:
    """Tests for build_complex."""

    def test_empty_functions(self):
        c = build_complex([], [])
        assert c.num_simplices() == 0

    def test_single_function(self):
        funcs = make_functions(["foo"])
        c = build_complex(funcs, [])
        assert c.num_simplices(0) == 1

    def test_two_functions_with_edge(self):
        funcs = make_functions(["a", "b"])
        edges = [make_edge("a", "b", funcs)]
        c = build_complex(funcs, edges)
        assert c.num_simplices(0) == 2
        assert c.num_simplices(1) >= 1

    def test_filtration_value_from_coupling(self):
        funcs = make_functions(["a", "b"])
        edges = [make_edge("a", "b", funcs, coupling=0.8)]
        c = build_complex(funcs, edges)
        # Filtration = 1.0 - 0.8 = 0.2
        edges_in_complex = c.get_simplices(1)
        assert any(s.filtration_value == pytest.approx(0.2) for s in edges_in_complex)

    def test_higher_simplices_from_file_grouping(self):
        funcs = make_functions(["a", "b", "c", "d"])
        c = build_complex(funcs, [], max_dimension=2)
        # 4 functions in same file → C(4,3) = 4 triangles
        triangles = c.get_simplices(2)
        assert len(triangles) == 4

    def test_no_self_edges(self):
        funcs = make_functions(["a"])
        edges = [make_edge("a", "a", funcs)]
        c = build_complex(funcs, edges)
        assert c.num_simplices(1) == 0

    def test_max_dimension_limit(self):
        funcs = make_functions(["a", "b", "c", "d", "e"])
        c = build_complex(funcs, [], max_dimension=1)
        # With max_dimension=1, no 2-simplices should be created
        assert c.num_simplices(2) == 0


class TestGetFilteredComplex:
    """Tests for get_filtered_complex."""

    def test_filter_at_zero(self):
        funcs = make_functions(["a", "b"])
        edges = [make_edge("a", "b", funcs, coupling=0.5)]
        c = build_complex(funcs, edges)
        filtered = get_filtered_complex(c, threshold=0.0)
        # At threshold 0.0, only simplices with filtration_value <= 0.0
        # Vertices have filtration 0.0, edge has filtration 0.5
        assert filtered.num_simplices(0) == 2
        assert filtered.num_simplices(1) == 0

    def test_filter_at_one(self):
        funcs = make_functions(["a", "b"])
        edges = [make_edge("a", "b", funcs, coupling=0.5)]
        c = build_complex(funcs, edges)
        filtered = get_filtered_complex(c, threshold=1.0)
        # At threshold 1.0, all simplices included
        assert filtered.num_simplices(0) == 2
        assert filtered.num_simplices(1) >= 1
