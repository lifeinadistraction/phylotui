# PhyloTUI

A TUI application to explore the tree of life, built with [Textual](https://textual.textualize.io/) and the [NCBI Datasets API](https://www.ncbi.nlm.nih.gov/datasets/docs/api-docs/).

![PhyloTUI Screenshot](screenshot.svg)

## Features

- **Search by name or TaxID**: Search for species using common names ("human", "e.coli", "mouse") or scientific names
- **Smart search disambiguation**: When multiple matches are found, select from a list; searches NCBI first, then Wikidata for fallback
- **Unified phylogenetic tree**: Visualize shared ancestry with species as leaves converging at common ancestors
- **Multi-species comparison**: Add multiple species to compare their evolutionary relationships
- **Detail panel**: View TaxID, rank, common name, and lineage for any selected node
- **Wikipedia integration**: Get brief descriptions from English Wikipedia for any taxonomic node

## Quick Start

### Prerequisites

- Python 3.14+
- [uv](https://github.com/astral-sh/uv) (package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/lifeinadistraction/phylotui
cd phylotui

# Install dependencies with uv
uv sync
```

### Running

```bash
# Run the application in terminal
uv run python ncbi_tree.py
```

The app starts with Homo sapiens (TaxID: 9606) loaded by default.

### Running in Browser

```bash
# Install web dependencies
uv sync --extra web

# Run in browser
uv run python serve.py
# Then visit http://localhost:8000
```

You can also use the CLI config with `textual-serve`:

```bash
uv run textual serve --config serve.toml
```

### Running Tests

```bash
# Run all tests
uv run pytest tests/ -v
```

## Usage

1. **Search**: Type a species name (e.g., "human", "e.coli", "cat") or TaxID in the search box and press Enter
2. **Navigate**: Use arrow keys to navigate the tree, Enter to expand/collapse nodes
3. **Select**: Click or press Enter on a node to view details in the right panel
4. **Compare**: Add multiple species to see their shared ancestry in the tree

### Keyboard Shortcuts

- `Ctrl+L` - Clear search input
- `Ctrl+R` - Reset tree (clear all species)
- `Q` - Quit

## Project Structure

```
.
├── ncbi_tree.py      # Main TUI application
├── serve.py          # Web server entry point (textual-serve)
├── serve.toml        # Web server config
├── pyproject.toml    # Project configuration (uv)
├── README.md         # This file
├── AGENTS.md         # Development guidelines for AI assistants
├── debug_api.py      # API debugging utility
└── tests/            # Test suite
```

## Architecture

- **NCBITaxonomyClient**: Handles NCBI Datasets API communication
- **WikipediaClient**: Fetches species descriptions from Wikipedia (async, non-blocking)
- **NCBITaxonomyApp**: Main Textual TUI application with grid layout (tree 65% | details 35%)
- **Unified tree visualization**: Shared ancestors appear once; species are leaves

## APIs Used

- [NCBI Datasets Taxonomy API](https://www.ncbi.nlm.nih.gov/datasets/docs/api-docs/) - Taxonomic data
- [Wikipedia REST API](https://en.wikipedia.org/api/rest_v1/) - Species descriptions

## License

MIT
