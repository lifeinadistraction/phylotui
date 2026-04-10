"""BDD tests for Wikipedia integration feature.

Feature: Wikipedia species information
  As a user
  I want to see a brief description from Wikipedia
  So that I can learn more about the selected taxon

  Scenario: Selecting a species shows Wikipedia description
    Given the app is loaded with human
    When the user clicks on "Homo sapiens" node
    Then the detail panel shows a brief Wikipedia description

  Scenario: Wikipedia description is fetched asynchronously
    Given a species is selected
    When the description is being fetched
    Then a loading indicator is shown
"""

import pytest
from ncbi_tree import NCBITaxonomyApp, WikipediaClient


def test_wikipedia_client_can_fetch_description():
    """Test that Wikipedia client can fetch description for a species."""
    client = WikipediaClient()
    description, found = client.get_description("Homo sapiens")
    assert found is True
    assert description is not None
    assert len(description) > 50
    assert "human" in description.lower()


def test_wikipedia_client_handles_missing_article():
    """Test that Wikipedia client handles missing articles gracefully."""
    client = WikipediaClient()
    description, found = client.get_description("NonExistentTaxonomicGroup12345")
    assert found is False
    assert "not found" in description.lower()


@pytest.mark.asyncio
async def test_detail_panel_shows_wikipedia_description():
    """Test that detail panel shows Wikipedia description for species."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(10):
            await pilot.pause()

        from textual.widgets import Tree

        tree = app.query_one("#results-tree", Tree)

        def find_node(node, name):
            if name in str(node.label):
                return node
            for child in node.children:
                result = find_node(child, name)
                if result:
                    return result
            return None

        species = find_node(tree.root, "Homo sapiens")
        if species:
            app.on_tree_node_selected(type("Event", (), {"node": species})())
            for _ in range(20):
                await pilot.pause()

        details = app.query_one("#details")
        detail_text = details.content

        assert "9606" in detail_text
        assert "Wikipedia" in detail_text
        assert "human" in detail_text.lower()
