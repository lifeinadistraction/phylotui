#!/usr/bin/env python3
"""
NCBI Tree of Life Application - TUI Version

A Textual TUI application to display taxonomic information from NCBI.
"""

import requests
from typing import Dict, List, Optional, Any
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Static, Tree
from textual.containers import Container
from textual import work


COMMON_NAME_MAP = {
    "e.coli": "Escherichia coli",
    "e coli": "Escherichia coli",
    "ecoli": "Escherichia coli",
    "human": "Homo sapiens",
    "dog": "Canis lupus familiaris",
    "cat": "Felis catus",
    "mouse": "Mus musculus",
    "rat": "Rattus norvegicus",
    "fruit fly": "Drosophila melanogaster",
    "fly": "Drosophila melanogaster",
    "zebrafish": "Danio rerio",
    "yeast": "Saccharomyces cerevisiae",
    "bread mold": "Neurospora crassa",
}


class NCBITaxonomyClient:
    """Client for interacting with NCBI Datasets Taxonomy API."""

    def __init__(self, base_url: str = "https://api.ncbi.nlm.nih.gov/datasets/v2"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update(
            {"Accept": "application/json", "Content-Type": "application/json"}
        )

    def resolve_common_name(self, query: str) -> str:
        """Resolve common names to scientific names."""
        query_lower = query.lower().strip()
        return COMMON_NAME_MAP.get(query_lower, query)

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
        resolved_taxons = [self.resolve_common_name(t) for t in taxons]
        payload = {"taxons": resolved_taxons}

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

    #tree-container {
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

    #results-tree {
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
        ("ctrl+r", "reset_tree", "Reset Tree"),
    ]

    LINEAGE_ORDER = [
        "domain",
        "kingdom",
        "phylum",
        "class",
        "order",
        "family",
        "genus",
        "species",
    ]

    def __init__(self):
        super().__init__()
        self.client = NCBITaxonomyClient()
        self.search_query = ""
        self.selected_taxon = None
        self.loaded_species = []
        self.tree_nodes = {}

    def compose(self) -> ComposeResult:
        """Create child widgets."""
        yield Header()

        with Container(id="search-container"):
            yield Input(
                placeholder="Enter species name or TaxID (e.g., Homo sapiens or 9606)...",
                id="search-input",
            )

        with Container(id="tree-container"):
            yield Tree("Taxonomy", id="results-tree")

        with Container(id="details-container"):
            yield Static("Select a taxon to view details", id="details")

        yield Static("Ready", id="status")

        yield Footer()

    def on_mount(self) -> None:
        """Handle mount event - load default taxon."""
        self.title = "NCBI Tree of Life Explorer"
        self.sub_title = "Search and explore taxonomic data"

        search_input = self.query_one("#search-input", Input)
        search_input.focus()

        self.load_taxon("9606")

    def on_input_submitted(self, event: Input.Submitted) -> None:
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
        try:
            self.update_status(f"Loading {taxon_query}...")

            resolved_query = self.client.resolve_common_name(taxon_query)
            if resolved_query != taxon_query:
                self.update_status(f"Resolved '{taxon_query}' to '{resolved_query}'...")

            result = self.client.get_taxonomy_data_report([resolved_query])

            if not result or "reports" not in result or not result["reports"]:
                self.update_status(f"No results found for: {taxon_query}")
                return

            reports = result.get("reports", [])

            for report in reports:
                tax = report.get("taxonomy", {})
                tax_id = tax.get("tax_id")
                if tax_id and not any(
                    s.get("taxonomy", {}).get("tax_id") == tax_id
                    for s in self.loaded_species
                ):
                    self.loaded_species.append(report)

            self.build_unified_tree()

            if reports:
                self.update_details(reports[0])

            self.update_status(f"Loaded {len(self.loaded_species)} species(s)")

        except Exception as e:
            self.update_status(f"Error: {str(e)}")

    def action_reset_tree(self) -> None:
        """Reset the tree to initial state."""
        self.loaded_species = []
        self.tree_nodes = {}
        tree = self.query_one("#results-tree", Tree)
        tree.clear()
        details = self.query_one("#details", Static)
        details.update("Select a taxon to view details")
        self.update_status("Tree cleared. Search to add species.")

    def build_unified_tree(self) -> None:
        """Build a unified tree showing shared ancestry."""
        tree = self.query_one("#results-tree", Tree)
        tree.clear()
        self.tree_nodes = {}

        all_lineage_data = []
        for species in self.loaded_species:
            tax = species.get("taxonomy", {})
            classification = tax.get("classification", {})
            species_name = tax.get("current_scientific_name", {}).get("name", "Unknown")
            species_tax_id = tax.get("tax_id")
            species_rank = tax.get("rank", "SPECIES")

            lineage_data = []
            for rank_name in self.LINEAGE_ORDER:
                if rank_name in classification:
                    cls = classification[rank_name]
                    lineage_data.append(
                        {
                            "rank": rank_name,
                            "name": cls.get("name"),
                            "tax_id": cls.get("id"),
                        }
                    )

            lineage_data.append(
                {
                    "rank": "species",
                    "name": species_name,
                    "tax_id": species_tax_id,
                    "is_species": True,
                }
            )
            all_lineage_data.append(lineage_data)

        if not all_lineage_data:
            return

        root_node = tree.root
        root_node.expand()

        for lineage in all_lineage_data:
            parent_node = root_node
            parent_key = "root"

            for i, level in enumerate(lineage):
                tax_id = level["tax_id"]
                name = level["name"]
                rank = level["rank"]
                is_species = level.get("is_species", False)

                node_key = str(tax_id)
                label = f"{name}" + (
                    f" [{rank.upper()}] (TaxID: {tax_id})"
                    if not is_species
                    else f" [{rank.upper()}] (TaxID: {tax_id})"
                )

                if node_key in self.tree_nodes:
                    parent_node = self.tree_nodes[node_key]
                    parent_key = node_key
                else:
                    new_node = parent_node.add(
                        label,
                        data={"tax_id": tax_id, "rank": rank, "is_species": is_species},
                    )
                    self.tree_nodes[node_key] = new_node
                    parent_node = new_node
                    parent_key = node_key

            parent_node.expand()

    def update_details(self, report: Dict[str, Any]) -> None:
        """Update the details panel with taxon information."""
        details = self.query_one("#details", Static)

        if "taxonomy" not in report:
            details.update("No details available")
            return

        tax = report["taxonomy"]
        tax_id = tax.get("tax_id", "N/A")
        name = tax.get("current_scientific_name", {}).get("name", "N/A")
        authority = tax.get("current_scientific_name", {}).get("authority", "N/A")
        rank = tax.get("rank", "N/A")
        common_name = tax.get("curator_common_name", "N/A")
        group_name = tax.get("group_name", "N/A")

        classification = tax.get("classification", {})
        lineage_parts = []
        for rank_name in self.LINEAGE_ORDER:
            if rank_name in classification:
                lineage_parts.append(classification[rank_name].get("name", ""))

        lineage_str = " > ".join(lineage_parts) if lineage_parts else "N/A"

        details_text = f"""[b]TaxID:[/b] {tax_id}
[b]Scientific Name:[/b] {name}
[b]Authority:[/b] {authority}
[b]Rank:[/b] {rank}
[b]Common Name:[/b] {common_name}
[b]Group:[/b] {group_name}

[b]Lineage:[/b]
{lineage_str}

[i]Use arrow keys to navigate[/i]
[i]Enter/Space to expand/collapse[/i]"""

        details.update(details_text)

    def update_status(self, message: str) -> None:
        """Update the status bar message."""
        try:
            status = self.query_one("#status", Static)
            status.update(message)
        except Exception:
            pass


if __name__ == "__main__":
    app = NCBITaxonomyApp()
    app.run()
