# NCBI Tree of Life Agent Guidelines

## Development Commands

- Run the application: `python3 ncbi_tree.py`
- Install dependencies: `uv sync` (or `uv add requests textual`)
- Run tests: `.venv/bin/python -m pytest tests/ -v`
- Debug API responses: `python3 debug_api.py`

## Project Structure

- `ncbi_tree.py`: Main TUI application for exploring NCBI taxonomy data (Textual-based)
- `debug_api.py`: Utility script for examining API responses
- `tests/`: Test suite with API client and TUI app tests

## Important Notes

- The application uses the NCBI Datasets v2 REST API
- No API key is required for basic taxonomy queries
- Rate limits apply (visible in API response headers: X-RateLimit-Limit)
- Primary API endpoints:
  - `/taxonomy` - Get taxonomy metadata
  - `/taxonomy/dataset_report` - Get taxonomy data report
  - `/taxonomy/taxon/{tax_id}/related_ids` - Get child/parent nodes
  - `/taxonomy/filtered_subtree` - Get filtered taxonomic subtree

## Testing Approach

- Tests use pytest with pytest-asyncio
- API client tests mock network calls or use real API
- TUI app tests check for widget presence and CSS structure

## Dependencies

- `textual>=8.2.3` - TUI framework
- `requests` - HTTP client for NCBI API
- `pytest`, `pytest-asyncio` - Testing framework
- `httpx` - Async HTTP client (for test mocking)
