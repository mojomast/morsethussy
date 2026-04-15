"""AST-based Python source code parser.

Extracts function definitions and call relationships from Python source code
using the stdlib `ast` module.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path
from typing import Optional

from morseth.models import CallEdge, Function


def parse_file(file_path: str | Path, module_prefix: str = "") -> tuple[list[Function], list[CallEdge]]:
    """Parse a single Python file and extract functions and call edges.

    Args:
        file_path: Path to the Python source file.
        module_prefix: Dot-separated module prefix for qualified names.

    Returns:
        Tuple of (functions, call_edges).
    """
    file_path = Path(file_path)
    try:
        source = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return [], []

    try:
        tree = ast.parse(source, filename=str(file_path))
    except SyntaxError:
        return [], []

    module_name = module_prefix or file_path.stem
    functions: list[Function] = []
    call_edges: list[CallEdge] = []

    # Extract all function/method definitions
    _extract_functions(tree, functions, str(file_path), module_name)

    # Extract call relationships
    _extract_calls(tree, call_edges, functions, str(file_path), module_name)

    return functions, call_edges


def parse_directory(
    directory: str | Path,
    language: str = "python",
) -> tuple[list[Function], list[CallEdge]]:
    """Parse all source files in a directory recursively.

    Args:
        directory: Path to the source directory.
        language: Programming language (only 'python' supported natively).

    Returns:
        Tuple of (functions, call_edges).
    """
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"Not a directory: {directory}")

    all_functions: list[Function] = []
    all_edges: list[CallEdge] = []

    if language == "python":
        pattern = "*.py"
    else:
        pattern = "*.py"  # Default to Python

    # Compute module prefix from directory name
    top_module = directory.name

    for py_file in sorted(directory.rglob(pattern)):
        # Skip __pycache__, .git, test directories for module prefix
        rel_path = py_file.relative_to(directory)
        parts = list(rel_path.parent.parts)

        # Build module prefix
        if parts and parts[0] not in ("__pycache__",):
            module_prefix = ".".join([top_module] + parts) if parts else top_module
        else:
            module_prefix = top_module

        # If the file is __init__.py, use parent as module
        if py_file.name == "__init__.py":
            module_prefix = ".".join([top_module] + list(rel_path.parent.parts)) if rel_path.parent.parts else top_module
        else:
            stem = py_file.stem
            module_prefix = ".".join([top_module] + list(rel_path.parent.parts) + [stem]) if rel_path.parent.parts else f"{top_module}.{stem}"

        functions, edges = parse_file(py_file, module_prefix)
        all_functions.extend(functions)
        all_edges.extend(edges)

    return all_functions, all_edges


def _extract_functions(
    tree: ast.AST,
    functions: list[Function],
    file_path: str,
    module_name: str,
    class_name: str = "",
) -> None:
    """Recursively extract function definitions from an AST."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            is_method = class_name != ""
            func = Function(
                name=node.name,
                file_path=file_path,
                line_number=node.lineno,
                module=module_name,
                is_method=is_method,
                class_name=class_name,
            )
            functions.append(func)

            # Also look for nested functions
            _extract_functions(node, functions, file_path, module_name, class_name)

        elif isinstance(node, ast.ClassDef):
            # Process class methods
            _extract_functions(node, functions, file_path, module_name, class_name=node.name)


def _extract_calls(
    tree: ast.AST,
    call_edges: list[CallEdge],
    functions: list[Function],
    file_path: str,
    module_name: str,
) -> None:
    """Extract call relationships from an AST.

    We track which function we're currently inside and find calls to
    other known functions.
    """
    # Build a lookup of qualified names
    func_lookup: dict[str, Function] = {}
    simple_lookup: dict[str, list[Function]] = {}  # name -> [Function, ...]
    for f in functions:
        func_lookup[f.qualified_name] = f
        simple_lookup.setdefault(f.name, []).append(f)

    # Walk the tree, tracking enclosing function
    _walk_calls(tree, call_edges, functions, func_lookup, simple_lookup, file_path, module_name, None)


def _walk_calls(
    tree: ast.AST,
    call_edges: list[CallEdge],
    functions: list[Function],
    func_lookup: dict[str, Function],
    simple_lookup: dict[str, list[Function]],
    file_path: str,
    module_name: str,
    current_func: Optional[Function],
) -> None:
    """Walk AST tracking current function context and collecting call edges."""
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Find the Function object for this definition
            func_obj = _find_function(node.name, file_path, module_name, node.lineno, functions)
            _walk_calls(node, call_edges, functions, func_lookup, simple_lookup, file_path, module_name, func_obj)

        elif isinstance(node, ast.ClassDef):
            _walk_calls(node, call_edges, functions, func_lookup, simple_lookup, file_path, module_name, current_func)

        elif isinstance(node, ast.Call) and current_func is not None:
            callee = _resolve_call(node, func_lookup, simple_lookup, module_name)
            if callee is not None and callee is not current_func:
                edge = CallEdge(caller=current_func, callee=callee)
                call_edges.append(edge)
            # Still walk children of the Call node
            _walk_calls(node, call_edges, functions, func_lookup, simple_lookup, file_path, module_name, current_func)

        else:
            _walk_calls(node, call_edges, functions, func_lookup, simple_lookup, file_path, module_name, current_func)


def _find_function(
    name: str,
    file_path: str,
    module_name: str,
    line_number: int,
    functions: list[Function],
) -> Optional[Function]:
    """Find a Function object matching the given criteria."""
    for f in functions:
        if f.name == name and f.file_path == file_path and f.line_number == line_number:
            return f
    return None


def _resolve_call(
    call_node: ast.Call,
    func_lookup: dict[str, Function],
    simple_lookup: dict[str, list[Function]],
    current_module: str,
) -> Optional[Function]:
    """Try to resolve a call node to a known Function object."""
    func_name = None

    if isinstance(call_node.func, ast.Name):
        # Simple function call: foo()
        func_name = call_node.func.id
    elif isinstance(call_node.func, ast.Attribute):
        # Method call: obj.method() or module.func()
        func_name = call_node.func.attr

    if func_name is None:
        return None

    # Try simple name lookup
    candidates = simple_lookup.get(func_name, [])
    if not candidates:
        return None

    # Prefer functions in the same module
    same_module = [f for f in candidates if f.module == current_module]
    if same_module:
        return same_module[0]

    return candidates[0]
