# Morseth — Topological Invariants of Code Structure

Morseth computes topological invariants of code structure using **persistent homology**. It maps your codebase to a filtered simplicial complex and computes persistence diagrams to reveal structural features at every scale — features invisible to traditional metrics like cyclomatic complexity or coupling scores.

## Why Topological Analysis?

Static analysis tools see code as a bag of metrics. They miss the **shape** of your codebase:

- **Structural holes** — gaps where code *should* be connected but isn't (missing abstractions, orphaned utilities)
- **Robustness of modularity** — whether module boundaries are genuine or fragile accidents
- **Topological drift** — how the "shape" degrades over time as small changes accumulate

Morseth applies **persistent homology** from algebraic topology to detect these features. Topological features directly predict maintainability risks:

| Homology Group | Feature | Code Meaning |
|---------------|---------|-------------|
| H₀ (β₀) | Connected components | Isolated code clusters that should communicate |
| H₁ (β₁) | 1-dimensional holes | Circular dependencies (the "knots") |
| H₂ (β₂) | 2-dimensional voids | Missing abstractions — gaps where a unifying interface should exist |

## Installation

```bash
pip install morseth
```

Or install from source:

```bash
git clone https://github.com/example/morseth.git
cd morseth
pip install -e .
```

**Zero external dependencies** — Morseth uses only the Python standard library (plus `pytest` for testing).

## Usage

### Analyze a Codebase

```bash
morseth analyze ./src --lang python --filtration-steps 30
```

Output:
```
Betti Numbers Across Filtration:

  β₀:  1 → 1 → 3 → 7 → 12  (connected components)
  β₁:  0 → 2 → 5 → 8 → 3   (circular deps)
  β₂:  0 → 0 → 1 → 2 → 0   (voids = missing abstractions)

Persistent Features (survive >60% of filtration range):
  H₁: birth=0.10 death=0.85  persistence=0.88

Fragile Features (survive <20% of filtration range):
  H₀: birth=0.35 death=0.39  persistence=0.05
```

### Compare Two Codebases

```bash
morseth diff ./src-before ./src-after --bottleneck-distance
```

### Track Topological Drift

```bash
morseth drift ./src --since 6m --metric wasserstein
```

### Generate Persistence Diagram

```bash
morseth diagram ./src --output persistence.svg
morseth diagram ./src --output barcode.svg --type barcode
```

### Find Critical Points

```bash
morseth critical ./src
```

### Python API

```python
from morseth.ast_parser import parse_directory
from morseth.simplicial import build_complex
from morseth.homology import compute_persistent_homology, compute_betti_numbers
from morseth.filtration import compute_filtration

# Parse source code
functions, edges = parse_directory("./src")

# Build simplicial complex
complex = build_complex(functions, edges, max_dimension=2)

# Compute persistent homology
diagram = compute_persistent_homology(complex)
betti = compute_betti_numbers(diagram, threshold=0.5)
print(f"Betti numbers: {betti}")

# Full filtration analysis
filtration = compute_filtration(complex, num_steps=20)
```

## Architecture

```
morseth/
├── __init__.py          # Package metadata
├── __main__.py          # python -m morseth support
├── cli.py               # Command-line interface (argparse)
├── models.py            # Data classes (Function, Simplex, Barcode, etc.)
├── ast_parser.py        # AST-based Python source code parser
├── simplicial.py        # Simplicial complex construction
├── homology.py          # Persistent homology computation (pure Python)
├── filtration.py        # Filtration analysis and feature classification
├── distance.py          # Bottleneck and Wasserstein distances
├── critical.py          # Critical point detection (Morse-theoretic)
├── diagram.py           # SVG persistence diagram generation
├── drift.py             # Topological drift over git history
└── tests/               # Comprehensive test suite
    ├── fixtures/        # Sample Python code for testing
    ├── test_models.py
    ├── test_ast_parser.py
    ├── test_simplicial.py
    ├── test_homology.py
    ├── test_filtration.py
    ├── test_distance.py
    ├── test_critical.py
    ├── test_diagram.py
    ├── test_drift.py
    ├── test_cli.py
    └── test_integration.py
```

### Key Algorithms

1. **AST → Simplicial Complex**: Parse source to AST, extract function definitions and call edges, build complex with coupling-weighted filtration
2. **Persistent Homology**: Pure Python boundary matrix reduction algorithm computing barcodes up to H₂
3. **Bottleneck/Wasserstein Distance**: For comparing persistence diagrams across versions
4. **Critical Point Detection**: Morse-theoretic analysis finding thresholds where topology undergoes "phase transitions"

### Simplicial Complex from Code

```
Vertices (0-simplices) = functions/methods
Edges    (1-simplices) = call relationships
Faces    (2-simplices) = triples of functions in the same file
Tetrahedra (3-simplices) = sets of 4+ functions in the same module
```

The complex is filtered by **coupling strength** (0.0 → 1.0). As the threshold increases, weaker connections are removed, and topology changes. Features that persist across a wide range are **robust** architectural features; those that appear and disappear quickly are **fragile** accidents of implementation.

## License

MIT
