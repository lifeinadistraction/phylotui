#!/usr/bin/env python3
"""
NCBI Tree of Life Application - TUI Version

A Textual TUI application to display taxonomic information from NCBI.
"""

import requests
from typing import Dict, List, Optional, Any
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Static, Tree
from textual.containers import Container, Horizontal
from textual import work


class NCBITaxonomyClient:
    """Client for interacting with NCBI Datasets Taxonomy API."""

    def __init__(self, base_url: str = "https://api.ncbi.nlm.nih.gov/datasets/v2"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update(
            {"Accept": "application/json", "Content-Type": "application/json"}
        )

    def get_taxonomy_metadata(self, taxons: List[str]) -> Dict[str, Any]:
        """Get taxonomy metadata for given taxon IDs or names."""
        endpoint = f"{self.base_url}/taxonomy"
        payload = {"taxons": taxons}

        try:
            response = self.session.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return {}

    def get_taxonomy_data_report(self, taxons: List[str]) -> Dict[str, Any]:
        """Get taxonomy data report for given taxon IDs or names."""
        endpoint = f"{self.base_url}/taxonomy/dataset_report"
        payload = {"taxons": taxons}

        try:
            response = self.session.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return {}

    def get_related_ids(
        self, tax_id: int, include_lineage: bool = False
    ) -> Dict[str, Any]:
        """Get child nodes and optionally parent nodes for a given taxon."""
        endpoint = f"{self.base_url}/taxonomy/taxon/{tax_id}/related_ids"
        params = {"include_lineage": str(include_lineage).lower()}

        try:
            response = self.session.get(endpoint, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return {}

    def get_filtered_subtree(self, taxons: List[str]) -> Dict[str, Any]:
        """Get a filtered taxonomic subtree including parent and child nodes."""
        endpoint = f"{self.base_url}/taxonomy/filtered_subtree"
        payload = {"taxons": taxons}

        try:
            response = self.session.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException:
            return {}


class NCBITaxonomyApp(App):
    """Textual TUI Application for NCBI Taxonomy Explorer."""

    CSS = """
    Screen {
        layout: grid;
        grid-size: 2 1;
        grid-columns: 1fr 40%;
    }

    #search-container {
        height: auto;
        padding: 1;
        border-bottom: solid $primary;
    }

    #results-container {
        height: 100%;
        border-right: solid $primary;
    }

    #details-container {
        height: 100%;
        padding: 1;
    }

    #status {
        dock: bottom;
        height: 1;
        background: $surface;
        padding: 0 1;
    }

    Input {
        margin-bottom: 1;
    }

    Tree {
        height: 100%;
    }

    Static#details {
        height: 100%;
        overflow-y: auto;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("ctrl+l", "clear_search", "Clear Search"),
    ]

    def __init__(self):
        super().__init__()
        self.client = NCBITaxonomyClient()
        self.search_query = ""
        self.selected_taxon = None
        self.current_results = None

    def compose(self) -> ComposeResult:
        """Create child widgets."""
        yield Header()

        with Container(id="search-container"):
            yield Input(
                placeholder="Enter species name or TaxID (e.g., Homo sapiens or 9606)...",
                id="search-input",
            )

        with Container(id="results-container"):
            yield Tree("Taxonomy", id="results-tree")

        with Container(id="details-container"):
            yield Static("Select a taxon to view details", id="details")

        yield Static("Ready", id="status")

        yield Footer()

    def on_mount(self) -> None:
        """Handle mount event - load default taxon."""
        self.title = "NCBI Tree of Life Explorer"
        self.sub_title = "Search and explore taxonomic data"

        # Set up search input handler
        search_input = self.query_one("#search-input", Input)
        search_input.focus()
        search_input.on_submit = self.on_search_submit

        # Load default taxon (Homo sapiens)
        self.load_taxon("9606")

    def on_search_submit(self, event: Input.Submitted) -> None:
        """Handle search submission."""
        query = event.value.strip()
        if query:
            self.load_taxon(query)

    def action_clear_search(self) -> None:
        """Clear the search input."""
        search_input = self.query_one("#search-input", Input)
        search_input.value = ""

    @work(exclusive=True)
    async def load_taxon(self, taxon_query: str) -> None:
        """Load taxonomy data for the given query."""
        status = (
            self.query_one("#status-bar", Static) if self.query("#status-bar") else None
        )

        try:
            # Update status
            self.update_status(f"Loading {taxon_query}...")

            # Fetch taxonomy metadata
            metadata = self.client.get_taxonomy_metadata([taxon_query])

            if not metadata or "taxonomy_nodes" not in metadata:
                self.update_status(f"No results found for: {taxon_query}")
                return

            self.current_results = metadata
            nodes = metadata.get("taxonomy_nodes", [])

            if nodes:
                # Update tree with results
                self.update_tree(nodes)

                # Update details panel for first result
                self.update_details(nodes[0])

                # Load children if available
                for node in nodes:
                    if "taxonomy" in node:
                        tax_id = node["taxonomy"].get("tax_id")
                        if tax_id:
                            self.load_children(tax_id)

            self.update_status(f"Loaded {len(nodes)} result(s)")

        except Exception as e:
            self.update_status(f"Error: {str(e)}")

    def update_tree(self, nodes: List[Dict[str, Any]]) -> None:
        """Update the results tree with taxonomy nodes."""
        tree = self.query_one("#results-tree", Tree)
        tree.clear()

        for node in nodes:
            if "taxonomy" in node:
                tax_info = node["taxonomy"]
                label = f"{tax_info.get('organism_name', 'Unknown')} ({tax_info.get('rank', 'N/A')}) [{tax_info.get('tax_id', 'N/A')}]"
                data = {
                    "tax_id": tax_info.get("tax_id"),
                    "name": tax_info.get("organism_name"),
                    "rank": tax_info.get("rank"),
                    "parent_tax_id": tax_info.get("parent_tax_id"),
                    "lineage": tax_info.get("lineage", []),
                    "children": tax_info.get("children", []),
                }

                # Add root node
                root = tree.root
                if root is None:
                    tree.root = tree.add(label, data=data)
                else:
                    tree.add(root, label, data=data)

                # Add placeholder for children
                children = tax_info.get("children", [])
                if children:
                    tree.add(
                        root,
                        f"[{len(children)} children - expand to load]",
                        data=None,
                    )

    def load_children(self, tax_id: int) -> None:
        """Load children for a given taxon."""
        try:
            related = self.client.get_related_ids(tax_id, include_lineage=False)
            if related and "taxonomy_nodes" in related:
                # Children loaded - can be used to populate tree
                pass
        except Exception:
            pass

    def update_details(self, node: Dict[str, Any]) -> None:
        """Update the details panel with taxon information."""
        details = self.query_one("#details", Static)

        if "taxonomy" not in node:
            details.update("No details available")
            return

        tax_info = node["taxonomy"]
        tax_id = tax_info.get("tax_id", "N/A")
        name = tax_info.get("organism_name", "N/A")
        rank = tax_info.get("rank", "N/A")
        parent_tax_id = tax_info.get("parent_tax_id", "N/A")
        lineage = tax_info.get("lineage", [])
        children = tax_info.get("children", [])

        details_text = f"""[b]TaxID:[/b] {tax_id}
[b]Scientific Name:[/b] {name}
[b]Rank:[/b] {rank}
[b]Parent TaxID:[/b] {parent_tax_id}
[b]Lineage Length:[/b] {len(lineage)} taxa
[b]Immediate Children:[/b] {len(children)} taxa

[i]Use arrow keys to navigate, Enter to expand/collapse[/i]"""

        details.update(details_text)

    def update_status(self, message: str) -> None:
        """Update the status bar message."""
        # Status bar may not exist during initial mount
        try:
            status = self.query_one("#status-bar", Static)
            status.update(message)
        except Exception:
            pass


if __name__ == "__main__":
    app = NCBITaxonomyApp()
    app.run()
