"""Tests for tree visualization showing taxonomic hierarchy."""

import pytest
from textual.events import Key
from ncbi_tree import NCBITaxonomyApp


@pytest.mark.asyncio
async def test_tree_shows_lineage():
    """Test that tree displays lineage hierarchy."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()

        tree = app.query_one("#results-tree")

        assert tree.root is not None
        assert len(tree.root.children) > 0


@pytest.mark.asyncio
async def test_tree_nodes_have_tax_id_data():
    """Test that tree nodes contain tax_id in their data."""
    app = NCBITaxonomyApp()
    async with app.run_test() as pilot:
        await pilot.pause()

        tree = app.query_one("#results-tree")

        root_children = list(tree.root.children)
        assert len(root_children) > 0

        first_child = root_children[0]
        assert first_child.data is not None
        assert "tax_id" in first_child.data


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
        root_children = list(tree.root.children)

        assert len(root_children) >= 2

        e_coli_found = False
        for node in root_children:
            if node.data and node.data.get("tax_id") == 562:
                e_coli_found = True
                break

        assert e_coli_found, "E. coli (TaxID: 562) should be in the tree"
