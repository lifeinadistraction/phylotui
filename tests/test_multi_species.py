"""BDD tests for multi-species search feature.

Feature: Multi-species comparison
  As a user
  I want to search for multiple species
  So that I can compare their taxonomic relationships

  Scenario: Adding a second species to the tree
    Given the app is loaded with Homo sapiens
    When the user searches for "Mus musculus" (mouse)
    Then both species should appear in the tree as leaves
    And their common lineage should be shared

  Scenario: Multiple species accumulate in the tree
    Given the app is loaded with Homo sapiens
    When the user searches for "Mus musculus"
    And the user searches for "Danio rerio" (zebrafish)
    Then all three species should appear as leaves in the tree
"""

import pytest
from ncbi_tree import NCBITaxonomyApp


@pytest.mark.asyncio
async def test_adding_second_species():
    """Test that searching for a second species adds it to the tree."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        tree = app.query_one("#results-tree")

        assert contains_species(tree, "Homo sapiens"), "Human should be in tree"

        input_widget = app.query_one("#search-input")
        input_widget.focus()
        input_widget.value = "mouse"
        await pilot.press("enter")
        for _ in range(10):
            await pilot.pause()

        assert contains_species(tree, "Homo sapiens"), "Human should still be in tree"
        assert contains_species(tree, "Mus musculus"), "Mouse should be in tree"


@pytest.mark.asyncio
async def test_three_species_comparison():
    """Test that searching for multiple species shows all three."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        tree = app.query_one("#results-tree")

        await search_and_wait(app, pilot, "mouse")
        await search_and_wait(app, pilot, "zebrafish")

        assert contains_species(tree, "Homo sapiens"), "Human should be in tree"
        assert contains_species(tree, "Mus musculus"), "Mouse should be in tree"
        assert contains_species(tree, "Danio rerio"), "Zebrafish should be in tree"


@pytest.mark.asyncio
async def test_common_ancestry_visualization():
    """Test that common ancestry is visualized."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        tree = app.query_one("#results-tree")

        await search_and_wait(app, pilot, "mouse")

        assert contains_species(tree, "Homo sapiens"), "Human should be in tree"
        assert contains_species(tree, "Mus musculus"), "Mouse should be in tree"

        all_labels = get_all_labels(tree)
        mammalia_count = sum(1 for l in all_labels if "Mammalia" in l)
        assert mammalia_count == 1, "Mammalia should appear once (shared)"


async def search_and_wait(app, pilot, query):
    """Helper to search for a species and wait for results."""
    input_widget = app.query_one("#search-input")
    input_widget.focus()
    input_widget.value = query
    await pilot.press("enter")
    for _ in range(10):
        await pilot.pause()


def get_all_labels(tree):
    """Get all labels from tree recursively."""
    labels = []

    def collect(node):
        labels.append(str(node.label))
        for child in node.children:
            collect(child)

    collect(tree.root)
    return labels


def contains_species(tree, species_name):
    """Check if tree contains a species by name."""
    labels = get_all_labels(tree)
    return any(species_name in label for label in labels)
