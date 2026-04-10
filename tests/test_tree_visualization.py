"""Tests for tree visualization showing taxonomic hierarchy."""

import pytest
from textual.events import Key
from ncbi_tree import NCBITaxonomyApp


@pytest.mark.asyncio
async def test_tree_shows_lineage():
    """Test that tree displays lineage hierarchy."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        tree = app.query_one("#results-tree")

        assert tree.root is not None

        all_labels = get_all_labels(tree)
        has_species = any("Homo sapiens" in l for l in all_labels)
        assert has_species, f"Homo sapiens should be in tree. Labels: {all_labels}"


@pytest.mark.asyncio
async def test_tree_nodes_have_tax_id_data():
    """Test that tree nodes contain tax_id in their data."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        for _ in range(5):
            await pilot.pause()

        tree = app.query_one("#results-tree")

        all_nodes = get_all_nodes(tree)
        non_root_nodes = [n for n in all_nodes if n.data is not None]
        assert len(non_root_nodes) > 0

        first_node = non_root_nodes[0]
        assert "tax_id" in first_node.data


@pytest.mark.asyncio
async def test_e_coli_tree_loads():
    """Test that e.coli search loads tree with proper hierarchy."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()
        await pilot.pause()

        input_widget = app.query_one("#search-input")
        input_widget.focus()
        await pilot.pause()

        input_widget.value = "e.coli"
        await pilot.pause()

        await pilot.press("enter")
        await pilot.pause()
        await pilot.pause()
        await pilot.pause()

        tree = app.query_one("#results-tree")

        all_labels = get_all_labels(tree)
        assert any("Escherichia coli" in label for label in all_labels), (
            f"E. coli should be in tree. Labels: {all_labels}"
        )


def get_all_labels(tree):
    """Get all labels from tree recursively."""
    labels = []

    def collect(node):
        labels.append(str(node.label))
        for child in node.children:
            collect(child)

    collect(tree.root)
    return labels


def get_all_nodes(tree):
    """Get all nodes from tree recursively."""
    nodes = []

    def collect(node):
        nodes.append(node)
        for child in node.children:
            collect(child)

    collect(tree.root)
    return nodes
