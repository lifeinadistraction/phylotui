# NCBI Tree of Life Agent Guidelines

## Development Commands

- Run the application: `python3 ncbi_tree.py`
- Install dependencies: `pip install requests`
- Debug API responses: `python3 debug_api.py`

## Project Structure

- `ncbi_tree.py`: Main application for exploring NCBI taxonomy data
- `debug_api.py`: Utility script for examining API responses

## Important Notes

- The application uses the NCBI Datasets v2 REST API
- No API key is required for basic taxonomy queries
- Rate limits apply (visible in API response headers: X-RateLimit-Limit)
- Primary endpoints used:
  - `/taxonomy` - Get taxonomy metadata
  - `/taxonomy/dataset_report` - Get taxonomy data report
  - `/taxonomy/taxon/{tax_id}/related_ids` - Get child/parent nodes
  - `/taxonomy/filtered_subtree` - Get filtered taxonomic subtree

## Testing Approach

- Run the main application to verify functionality
- Check debug_api.py output to understand API response formats
- Monitor console output for successful data retrieval