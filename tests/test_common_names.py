"""Tests for common name resolution."""

import pytest
from ncbi_tree import NCBITaxonomyClient


def test_resolve_common_name_e_coli():
    """Test that resolve_common_name converts e.coli to Escherichia coli."""
    client = NCBITaxonomyClient()
    resolved = client.resolve_common_name("e.coli")
    assert resolved == "Escherichia coli"


def test_resolve_common_name_human():
    """Test that resolve_common_name converts human to Homo sapiens."""
    client = NCBITaxonomyClient()
    resolved = client.resolve_common_name("human")
    assert resolved == "Homo sapiens"


def test_resolve_common_name_preserves_unknown():
    """Test that unknown names are returned as-is."""
    client = NCBITaxonomyClient()
    resolved = client.resolve_common_name("UnknownSpecies")
    assert resolved == "UnknownSpecies"


def test_common_name_e_coli_search():
    """Test that searching e.coli returns Escherichia coli."""
    client = NCBITaxonomyClient()
    result = client.get_taxonomy_data_report(["e.coli"])
    assert "reports" in result
    assert len(result["reports"]) > 0
    first_report = result["reports"][0]
    assert "taxonomy" in first_report
    tax = first_report["taxonomy"]
    assert tax["tax_id"] == 562
    assert "Escherichia coli" in tax["current_scientific_name"]["name"]


def test_common_name_human_search():
    """Test that 'human' is resolved to Homo sapiens."""
    client = NCBITaxonomyClient()
    result = client.get_taxonomy_data_report(["human"])
    assert "reports" in result
    assert len(result["reports"]) > 0
    first_report = result["reports"][0]
    tax = first_report["taxonomy"]
    assert tax["tax_id"] == 9606
