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

  Scenario: NCBI search falls back to Wikidata
    Given the app is loaded
    When the user searches for a common name that NCBI doesn't know
    Then Wikidata is searched as a fallback
"""

import pytest
from ncbi_tree import NCBITaxonomyApp, NCBISearchClient, WikidataClient, TaxonomyMatch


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


def test_wikidata_client_can_search():
    """Test that WikidataClient can search for taxa."""
    client = WikidataClient()
    matches = client.search("shark")
    assert len(matches) >= 1
    assert any("Selachimorpha" in m.scientific_name for m in matches)


def test_wikidata_client_returns_scientific_name():
    """Test that Wikidata returns scientific names."""
    client = WikidataClient()
    matches = client.search("shark")
    assert len(matches) >= 1
    shark_match = next(
        (m for m in matches if "Selachimorpha" in m.scientific_name), None
    )
    assert shark_match is not None
    assert shark_match.source == "wikidata"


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


def test_taxonomy_match_source_label():
    """Test TaxonomyMatch source label."""
    ncbi_match = TaxonomyMatch(
        tax_id=9606,
        scientific_name="Homo sapiens",
        common_name="human",
        rank="species",
        division="primates",
        source="ncbi",
    )
    assert ncbi_match.source_label == ""

    wikidata_match = TaxonomyMatch(
        tax_id=0,
        scientific_name="Selachimorpha",
        common_name="shark",
        rank="",
        division="",
        source="wikidata",
    )
    assert wikidata_match.source_label == "[Wikidata]"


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


@pytest.mark.asyncio
async def test_wikidata_fallback_for_mulatta():
    """Test that searching 'mulatta' falls back to Wikidata and loads Macaca mulatta.

    Given a general search term I'm guided through a disambiguation process
    which allows me to add a species to the tree.

    Scenario: NCBI search fails, Wikidata fallback succeeds
      Given I search for "mulatta"
      When NCBI returns no results
      Then Wikidata is searched as a fallback
      And "Macaca mulatta" (rhesus macaque) is found
      And the species is loaded into the tree
    """
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        input_widget = app.query_one("#search-input")
        input_widget.focus()
        input_widget.value = "mulatta"
        await pilot.press("enter")

        # Wait for NCBI search (fast) then Wikidata search (~3s) then load
        # Use enough pauses to handle slow CI environments
        for _ in range(200):
            await pilot.pause()

        status = app.query_one("#status")
        content = status.content.lower()

        # Should mention Wikidata was searched or that results were found
        assert "wikidata" in content or "macaca" in content or "loaded" in content, (
            f"Status should mention Wikidata fallback or loaded species: {content}"
        )

        # Check that Macaca mulatta was loaded
        tree = app.query_one("#results-tree")

        def collect_labels(node):
            labels = [str(node.label)]
            for child in node.children:
                labels.extend(collect_labels(child))
            return labels

        all_labels = collect_labels(tree.root)
        has_macaca = any("macaca" in label.lower() for label in all_labels)
        assert has_macaca, f"Macaca mulatta should be in tree. Labels: {all_labels}"


@pytest.mark.asyncio
async def test_cat_search_shows_common_name():
    """Test that searching 'cat' shows Felis catus with common name in label.

    Scenario: Common name resolution preserves search term
      Given I search for "cat"
      When COMMON_NAME_MAP resolves it to "Felis catus"
      Then the tree label should read "Felis catus (cat)"
    """
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        input_widget = app.query_one("#search-input")
        input_widget.focus()
        input_widget.value = "cat"
        await pilot.press("enter")

        # Wait for species to load
        for _ in range(100):
            await pilot.pause()

        tree = app.query_one("#results-tree")

        def collect_labels(node):
            labels = [str(node.label)]
            for child in node.children:
                labels.extend(collect_labels(child))
            return labels

        all_labels = collect_labels(tree.root)
        has_felis = any("felis catus" in label.lower() for label in all_labels)
        assert has_felis, f"Felis catus should be in tree. Labels: {all_labels}"

        has_common_name = any("(cat)" in label.lower() for label in all_labels)
        assert has_common_name, (
            f"Tree label should include '(cat)'. Labels: {all_labels}"
        )
