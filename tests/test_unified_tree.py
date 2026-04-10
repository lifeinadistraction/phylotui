"""BDD tests for unified tree visualization with shared ancestry.

Feature: Unified phylogenetic tree
  As a user
  I want to see a unified tree showing shared ancestry
  So that I can visualize how species are related

  Scenario: Human and cat share common ancestors
    Given the app is reset
    When the user searches for "human" and then "cat"
    Then the tree shows a single tree with shared ancestors
    And common ranks appear only once
    And both species are leaves of the same tree

  Scenario: Tree structure shows divergence point
    Given the app is reset
    When the user searches for "human" and "mouse"
    Then both share Mammalia as common ancestor
    And the tree diverges at an appropriate rank
"""

import pytest
from ncbi_tree import NCBITaxonomyApp


@pytest.mark.asyncio
async def test_human_and_cat_unified_tree():
    """Test that human and cat share common ancestors in tree."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()

        app.action_reset_tree()
        await pilot.pause()

        await search_species(app, pilot, "human")
        await search_species(app, pilot, "cat")

        tree = app.query_one("#results-tree")

        all_labels = get_all_node_labels(tree)

        has_human = any("Homo sapiens" in label for label in all_labels)
        has_cat = any("Felis catus" in label for label in all_labels)
        assert has_human and has_cat, "Both species should be in tree"

        assert tree.root is not None


@pytest.mark.asyncio
async def test_no_duplicate_common_ranks():
    """Test that common taxonomic ranks are not duplicated."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()

        app.action_reset_tree()
        await pilot.pause()

        await search_species(app, pilot, "human")
        await search_species(app, pilot, "mouse")

        tree = app.query_one("#results-tree")

        all_labels = get_all_node_labels(tree)

        mammalia_count = sum(1 for label in all_labels if "Mammalia" in label)
        assert mammalia_count == 1, (
            f"Mammalia should appear only once, got {mammalia_count}"
        )

        chordata_count = sum(1 for label in all_labels if "Chordata" in label)
        assert chordata_count == 1, (
            f"Chordata should appear only once, got {chordata_count}"
        )

        eukaryota_count = sum(1 for label in all_labels if "Eukaryota" in label)
        assert eukaryota_count == 1, (
            f"Eukaryota should appear only once, got {eukaryota_count}"
        )


@pytest.mark.asyncio
async def test_tree_branches_at_divergence():
    """Test that tree branches at the point of divergence."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()

        app.action_reset_tree()
        await pilot.pause()

        await search_species(app, pilot, "human")
        await search_species(app, pilot, "mouse")

        tree = app.query_one("#results-tree")

        human_node = find_node_by_label(tree, "Homo sapiens")
        mouse_node = find_node_by_label(tree, "Mus musculus")

        assert human_node is not None, "Homo sapiens should be in tree"
        assert mouse_node is not None, "Mus musculus should be in tree"

        human_path = get_node_path(tree, human_node)
        mouse_path = get_node_path(tree, mouse_node)

        common_tax_ids = set()
        for h_node in human_path:
            h_tax_id = h_node.data.get("tax_id") if h_node.data else None
            if h_tax_id:
                for m_node in mouse_path:
                    m_tax_id = m_node.data.get("tax_id") if m_node.data else None
                    if m_tax_id == h_tax_id:
                        common_tax_ids.add(h_tax_id)

        assert 40674 in common_tax_ids, (
            f"Mammalia (40674) should be shared ancestor, got {common_tax_ids}"
        )


async def search_species(app, pilot, query):
    """Helper to search for a species."""
    input_widget = app.query_one("#search-input")
    input_widget.focus()
    input_widget.value = query
    await pilot.press("enter")
    await pilot.pause()
    await pilot.pause()
    await pilot.pause()


def get_all_node_labels(tree):
    """Get all labels recursively from tree."""
    labels = []

    def collect(node):
        labels.append(str(node.label))
        for child in node.children:
            collect(child)

    collect(tree.root)
    return labels


def find_node_by_label(tree, label_substring):
    """Find a node by label substring."""

    def search(node):
        if label_substring in str(node.label):
            return node
        for child in node.children:
            result = search(child)
            if result:
                return result
        return None

    return search(tree.root)


def get_node_path(tree, target_node):
    """Get the path from root to target node."""
    path = []

    def search(node, current_path):
        current_path = current_path + [node]
        if node == target_node:
            return current_path
        for child in node.children:
            result = search(child, current_path)
            if result:
                return result
        return None

    return search(tree.root, [])
