# PhyloTUI Agent Guidelines

## Project Overview

PhyloTUI is a TUI-based NCBI Tree of Life application using Python with the Textual library. It allows users to search for species by name or TaxID and displays taxonomic information in a unified tree view showing shared ancestry.

## Development Commands

- Run the application: `uv run python ncbi_tree.py`
- Run in browser: `uv run python serve.py` (requires `uv sync --extra web`)
- Install dependencies: `uv sync`
- Run tests: `uv run pytest tests/ -v`
- Debug API responses: `uv run python debug_api.py`

## Project Structure

- `ncbi_tree.py` - Main TUI application
  - `WikipediaClient` - Fetches Wikipedia descriptions (async via threading)
  - `NCBITaxonomyClient` - NCBI Datasets API client
  - `NCBISearchClient` - NCBI ESearch API client for search disambiguation
  - `WikidataClient` - Wikidata API client for fallback search
  - `TaxonomyMatch` - Dataclass for search results
  - `NCBITaxonomyApp` - Textual TUI application
- `serve.py` - Web server entry point (textual-serve)
- `serve.toml` - Web server config
- `debug_api.py` - Utility script for examining API responses
- `tests/` - Test suite (43 tests, all passing)
- `pyproject.toml` - Project configuration using uv

## Key Implementation Details

### Tree Visualization
- Unified tree: shared ancestors appear once, species are leaves
- `build_unified_tree()` creates tree from loaded species
- Species nodes are marked with `[bold green]●[/bold green]`
- Internal nodes are marked with `○`

### Node Data Structure
```python
{
    "tax_id": int,
    "rank": str,  # "species", "genus", "family", etc.
    "is_species": bool,  # True only for species nodes
    "report": dict | None,  # Full NCBI report for species nodes
    "name": str,  # Scientific name
}
```

### Wikipedia Integration
- Uses scientific name for Wikipedia lookup
- Fetches asynchronously in background thread to avoid blocking
- Returns "Wikipedia page not found" for missing pages
- Uses `call_next()` to safely update UI from worker thread

### Detail Panel
- Shows TaxID, Rank, Common name, Lineage for species nodes
- Shows TaxID and Rank for non-species nodes
- Wikipedia description appended below details

### Grid Layout
- `grid-size: 2 3` with `grid-columns: 1fr 35%`
- Tree (65%) | Details (35%)
- Tree nodes auto-expand on load

### Search Disambiguation
- COMMON_NAME_MAP provides instant resolution for known names (e.g., "human" → "Homo sapiens")
- NCBISearchClient uses NCBI ESearch + ESummary for other queries
- When multiple matches found, user can type a number (1-9) to select
- Uses threading + call_next() for non-blocking async fetching

## Important Notes

### API Endpoints Used
- `POST /taxonomy/dataset_report` - Get taxonomy data with lineage
- `GET esearch.fcgi?db=taxonomy` - Search taxonomy (NCBI Entrez)
- `GET esummary.fcgi?db=taxonomy` - Get taxonomy summaries
- Wikipedia REST API `/page/summary/{title}`
- Wikidata API `wbsearchentities` - Fallback search for common names

### Rate Limits
- NCBI Datasets API: Rate limits visible in response headers (`X-RateLimit-Limit`)
- NCBI ESearch: Standard Entrez rate limits (3 req/sec without API key)
- Wikidata API: Standard Wikimedia rate limits
- Wikipedia API: Requires User-Agent header

### LINEAGE_ORDER
```python
["domain", "kingdom", "phylum", "class", "order", "family", "genus", "species"]
```

### Common Name Resolution
Maps common names to scientific names:
- "human" → "Homo sapiens"
- "e.coli" / "ecoli" → "Escherichia coli"
- "mouse" → "Mus musculus"
- etc.

## Testing Approach

- Tests use pytest with pytest-asyncio
- BDD-style test names and descriptions
- API client tests mock network calls or use real API
- TUI app tests use `app.run_test()` with Textual's pilot

## Dependencies

- `textual>=8.2.3` - TUI framework
- `requests>=2.33.1` - HTTP client for NCBI/Wikipedia APIs
- `pytest>=9.0.3`, `pytest-asyncio>=1.3.0` - Testing framework
- `httpx>=0.28.1` - Async HTTP client (for test mocking)
- `textual-dev>=1.8.0` - Textual development tools

## Common Tasks

### Adding a new test
1. Create or find test file in `tests/`
2. Use BDD-style naming: `test_feature_scenario()`
3. Run with `uv run pytest tests/test_file.py -v`

### Debugging the TUI
- Use `python3 debug_api.py` to inspect API responses
- Add `await pilot.pause()` in tests for timing issues
- Check `tree.root` and `node.data` for node structure

### Handling API changes
- NCBI API: Check `https://www.ncbi.nlm.nih.gov/datasets/docs/api-docs/`
- Wikipedia API: Check `https://en.wikipedia.org/api/rest_v1/`
