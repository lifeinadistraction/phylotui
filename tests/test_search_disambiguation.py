"""BDD tests for search disambiguation feature.

Feature: Taxonomy search with disambiguation
  As a user
  I want to search for species by name
  So that I can add them to the comparison

  Scenario: Search for Drosophila shows multiple matches
    Given the app is loaded
    When the user types "Drosophila" in the search box
    Then the app shows multiple matches

  Scenario: Single match auto-selects
    Given the app is loaded
    When the user searches for "homo sapiens"
    Then the taxon is loaded directly

  Scenario: No matches shows feedback
    Given the app is loaded
    When the user searches for a term with no results
    Then a message is shown indicating no results
"""

import pytest
from ncbi_tree import NCBITaxonomyApp, NCBISearchClient, TaxonomyMatch


def test_ncbi_search_client_can_search():
    """Test that NCBISearchClient can search NCBI taxonomy."""
    client = NCBISearchClient()
    matches = client.search("Drosophila")
    assert len(matches) > 1
    assert any(m.scientific_name == "Drosophila" for m in matches)


def test_ncbi_search_client_handles_species_query():
    """Test that search handles species query without crashing."""
    client = NCBISearchClient()
    matches = client.search("homo sapiens")
    assert isinstance(matches, list)


def test_ncbi_search_client_handles_no_results():
    """Test that search handles no results gracefully."""
    client = NCBISearchClient()
    matches = client.search("nonexistentxyz12345")
    assert matches == []


def test_ncbi_search_client_short_query():
    """Test that short queries return empty results."""
    client = NCBISearchClient()
    matches = client.search("a")
    assert matches == []


def test_taxonomy_match_display_name():
    """Test TaxonomyMatch display name formatting."""
    match_with_common = TaxonomyMatch(
        tax_id=9606,
        scientific_name="Homo sapiens",
        common_name="human",
        rank="species",
        division="primates",
    )
    assert match_with_common.display_name == "Homo sapiens (human)"

    match_without_common = TaxonomyMatch(
        tax_id=9605,
        scientific_name="Homo",
        common_name="",
        rank="genus",
        division="primates",
    )
    assert match_without_common.display_name == "Homo"


@pytest.mark.asyncio
async def test_search_triggers_ncbi_search():
    """Test that searching triggers NCBI search."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        input_widget = app.query_one("#search-input")
        input_widget.focus()
        input_widget.value = "Drosophila"
        await pilot.press("enter")

        for _ in range(30):
            await pilot.pause()

        status = app.query_one("#status")
        content = status.content.lower()
        assert "found" in content or "drosophila" in content or "loading" in content
