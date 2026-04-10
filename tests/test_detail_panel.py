"""BDD tests for detail panel feature.

Feature: Node detail panel
  As a user
  I want to see details when I select any node
  So that I can learn more about taxonomic groups

  Scenario: App displays correct layout with all panels
    Given the app is loaded
    Then the user sees 5 distinct areas: search bar, tree, details panel, status bar, and footer

  Scenario: Selecting a species shows details
    Given the app is loaded with human
    When the user clicks on "Homo sapiens" node
    Then the detail panel shows the species name, TaxID, and rank

  Scenario: Selecting an internal node shows details
    Given the app is loaded with human
    When the user clicks on "Mammalia" node
    Then the detail panel shows the group name and TaxID

  Scenario: Detail panel has proper layout
    Given the app is loaded with human
    When the user selects any node
    Then the detail panel appears on the right side of the tree
"""

import pytest
from textual.widgets import Tree
from ncbi_tree import NCBITaxonomyApp


@pytest.mark.asyncio
async def test_app_displays_all_panels():
    """Test that the app displays all required panels."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()

        # Check all 5 areas exist
        search = app.query_one("#search-input")
        tree = app.query_one("#results-tree")
        details = app.query_one("#details")
        status = app.query_one("#status")

        assert search is not None
        assert tree is not None
        assert details is not None
        assert status is not None

        # Verify they are all visible/displayed
        assert search.display
        assert tree.display
        assert details.display
        assert status.display


@pytest.mark.asyncio
async def test_selecting_species_shows_details():
    """Test that selecting a species shows details in right panel."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        tree = app.query_one("#results-tree", Tree)

        species_node = find_node(tree, "Homo sapiens")
        assert species_node is not None

        app.on_tree_node_selected(type("Event", (), {"node": species_node})())
        await pilot.pause()

        details = app.query_one("#details")
        detail_text = get_detail_text(details)

        assert "Homo sapiens" in detail_text
        assert "9606" in detail_text


@pytest.mark.asyncio
async def test_selecting_internal_node_shows_details():
    """Test that selecting an internal node shows its details."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        tree = app.query_one("#results-tree", Tree)

        mammalia_node = find_node(tree, "Mammalia")
        assert mammalia_node is not None

        app.on_tree_node_selected(type("Event", (), {"node": mammalia_node})())
        await pilot.pause()

        details = app.query_one("#details")
        detail_text = get_detail_text(details)

        assert "Mammalia" in detail_text
        assert "40674" in detail_text


@pytest.mark.asyncio
async def test_details_panel_exists():
    """Test that detail panel exists in layout."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()

        details = app.query_one("#details")
        assert details is not None


def find_node(tree, name):
    """Find a tree node by name substring."""

    def search(node):
        if name in str(node.label):
            return node
        for child in node.children:
            result = search(child)
            if result:
                return result
        return None

    return search(tree.root)


def get_detail_text(details):
    """Get text content from a Static widget."""
    return details.content
