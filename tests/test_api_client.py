"""Tests for the NCBI Taxonomy API Client."""

from pytest import MonkeyPatch


def test_client_can_be_instantiated():
    """Test that NCBITaxonomyClient can be created."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    assert client is not None
    assert client.base_url == "https://api.ncbi.nlm.nih.gov/datasets/v2"


def test_client_has_required_methods():
    """Test that client has all required API methods."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    assert hasattr(client, "get_taxonomy_metadata")
    assert hasattr(client, "get_taxonomy_data_report")
    assert hasattr(client, "get_related_ids")
    assert hasattr(client, "get_filtered_subtree")


def test_get_taxonomy_metadata_returns_dict():
    """Test that get_taxonomy_metadata returns a dictionary."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    # Without network, should return empty dict on error
    result = client.get_taxonomy_metadata(["9606"])
    assert isinstance(result, dict)


def test_get_taxonomy_data_report_returns_dict():
    """Test that get_taxonomy_data_report returns a dictionary."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    result = client.get_taxonomy_data_report(["9606"])
    assert isinstance(result, dict)


def test_get_related_ids_returns_dict():
    """Test that get_related_ids returns a dictionary."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    result = client.get_related_ids(9606)
    assert isinstance(result, dict)


def test_get_filtered_subtree_returns_dict():
    """Test that get_filtered_subtree returns a dictionary."""
    from ncbi_tree import NCBITaxonomyClient

    client = NCBITaxonomyClient()
    result = client.get_filtered_subtree(["9606"])
    assert isinstance(result, dict)
