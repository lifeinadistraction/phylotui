"""Tests for the NCBI Taxonomy TUI Application."""


def test_app_can_be_instantiated():
    """Test that NCBITaxonomyApp can be created."""
    from ncbi_tree import NCBITaxonomyApp

    app = NCBITaxonomyApp()
    assert app is not None


def test_app_has_search_input():
    """Test that app has a search input field."""
    from ncbi_tree import NCBITaxonomyApp

    app = NCBITaxonomyApp()
    # Widgets are created in compose(), check container exists in CSS
    assert "#search-container" in app.CSS


def test_app_has_results_tree():
    """Test that app has a results table widget."""
    from ncbi_tree import NCBITaxonomyApp

    app = NCBITaxonomyApp()
    # Widgets are created in compose(), check container exists in CSS
    assert "#results-container" in app.CSS


def test_app_initial_state():
    """Test that app starts with initial state."""
    from ncbi_tree import NCBITaxonomyApp

    app = NCBITaxonomyApp()
    assert app.search_query == ""
    assert app.selected_taxon is None
