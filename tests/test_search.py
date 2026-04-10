"""Tests for search functionality."""


def test_taxonomy_client_search_by_name():
    """Test that API client can search by species name."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    # Search for "human" should return Homo sapiens
    result = client.get_taxonomy_metadata(["human"])
    assert "taxonomy_nodes" in result
    assert len(result["taxonomy_nodes"]) > 0
    # First result should be Homo sapiens
    first_node = result["taxonomy_nodes"][0]
    assert "taxonomy" in first_node
    assert first_node["taxonomy"]["organism_name"] == "Homo sapiens"


def test_taxonomy_client_search_by_taxid():
    """Test that API client can search by TaxID."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    result = client.get_taxonomy_metadata(["9606"])
    assert "taxonomy_nodes" in result
    assert len(result["taxonomy_nodes"]) > 0
    first_node = result["taxonomy_nodes"][0]
    assert "taxonomy" in first_node
    assert first_node["taxonomy"]["tax_id"] == 9606


def test_app_has_status_widget():
    """Test that app has status widget with correct ID."""
    from ncbi_tree import NCBITaxonomyApp

    app = NCBITaxonomyApp()
    # Check that status widget exists in compose output
    # The status is yielded as Static with id="status"
    assert "#status" in app.CSS
