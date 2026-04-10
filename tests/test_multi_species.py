"""BDD tests for multi-species search feature.

Feature: Multi-species comparison
  As a user
  I want to search for multiple species
  So that I can compare their taxonomic relationships

  Scenario: Adding a second species to the tree
    Given the app is loaded with Homo sapiens
    When the user searches for "Mus musculus" (mouse)
    Then both species should appear in the tree
    And their common lineage should be highlighted

  Scenario: Multiple species accumulate in the tree
    Given the app is loaded with Homo sapiens
    When the user searches for "Mus musculus"
    And the user searches for "Danio rerio" (zebrafish)
    Then all three species should appear in the tree
"""

import pytest
from ncbi_tree import NCBITaxonomyApp


@pytest.mark.asyncio
async def test_adding_second_species():
    """Test that searching for a second species adds it to the tree."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        await pilot.pause()

        tree = app.query_one("#results-tree")

        assert len(tree.root.children) == 1
        first_species = list(tree.root.children)[0]
        assert "Homo sapiens" in str(first_species.label)

        input_widget = app.query_one("#search-input")
        input_widget.focus()
        input_widget.value = "mouse"
        await pilot.press("enter")
        await pilot.pause()
        await pilot.pause()
        await pilot.pause()

        assert len(tree.root.children) == 2

        species_labels = [str(node.label) for node in tree.root.children]
        assert any("Homo sapiens" in label for label in species_labels)
        assert any("Mus musculus" in label for label in species_labels)


@pytest.mark.asyncio
async def test_three_species_comparison():
    """Test that searching for multiple species shows all three."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        await pilot.pause()

        tree = app.query_one("#results-tree")

        await search_and_wait(app, pilot, "mouse")
        await search_and_wait(app, pilot, "zebrafish")

        assert len(tree.root.children) == 3

        species_labels = [str(node.label) for node in tree.root.children]
        assert any("Homo sapiens" in label for label in species_labels)
        assert any("Mus musculus" in label for label in species_labels)
        assert any("Danio rerio" in label for label in species_labels)


@pytest.mark.asyncio
async def test_common_ancestry_visualization():
    """Test that common ancestry is visualized."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        await pilot.pause()

        tree = app.query_one("#results-tree")

        await search_and_wait(app, pilot, "mouse")

        species_nodes = list(tree.root.children)
        assert len(species_nodes) == 2

        mouse_node = None
        for node in species_nodes:
            if "Mus musculus" in str(node.label):
                mouse_node = node
                break

        assert mouse_node is not None

        mouse_lineage = [str(child.label) for child in mouse_node.children]

        mouse_lineage_names = [label.split("[")[0].strip() for label in mouse_lineage]

        assert "Metazoa" in mouse_lineage_names or "Eukaryota" in mouse_lineage_names
        assert "Chordata" in mouse_lineage_names
        assert "Mammalia" in mouse_lineage_names


async def search_and_wait(app, pilot, query):
    """Helper to search for a species and wait for results."""
    input_widget = app.query_one("#search-input")
    input_widget.focus()
    input_widget.value = query
    await pilot.press("enter")
    await pilot.pause()
    await pilot.pause()
    await pilot.pause()
