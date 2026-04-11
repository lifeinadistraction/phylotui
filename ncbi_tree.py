#!/usr/bin/env python3
"""
NCBI Tree of Life Application - TUI Version

A Textual TUI application to display taxonomic information from NCBI.
"""

import requests
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Static, Tree, ListView, ListItem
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


class WikipediaClient:
    """Client for fetching Wikipedia descriptions."""

    BASE_URL = "https://en.wikipedia.org/api/rest_v1/page/summary"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "User-Agent": "PhyloTUI/1.0 (Python Textual App; https://github.com/lifeinadistraction/phylotui)",
            }
        )

    def get_description(self, scientific_name: str) -> tuple[Optional[str], bool]:
        """Get Wikipedia description for a scientific name.

        Returns:
            Tuple of (description, found) where found indicates if page exists.
        """
        try:
            response = self.session.get(
                f"{self.BASE_URL}/{scientific_name.replace(' ', '_')}"
            )
            if response.status_code == 200:
                data = response.json()
                return data.get("extract", ""), True
            elif response.status_code == 404:
                return "Wikipedia page not found", False
            return None, False
        except requests.exceptions.RequestException:
            return None, False


@dataclass
class TaxonomyMatch:
    """Represents a taxonomy search match."""

    tax_id: int
    scientific_name: str
    common_name: str
    rank: str
    division: str
    source: str = "ncbi"

    @property
    def display_name(self) -> str:
        """Return display name with common name if available."""
        if self.common_name:
            return f"{self.scientific_name} ({self.common_name})"
        return self.scientific_name

    @property
    def source_label(self) -> str:
        """Return label for the source of this match."""
        if self.source == "wikidata":
            return "[Wikidata]"
        return ""


class NCBISearchClient:
    """Client for searching NCBI taxonomy using ESearch + ESummary."""

    ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "PhyloTUI/1.0 (Python Textual App; https://github.com/lifeinadistraction/phylotui)"
            }
        )

    def search(self, query: str, max_results: int = 10) -> List[TaxonomyMatch]:
        """Search NCBI taxonomy by name.

        Args:
            query: Search term (common or scientific name)
            max_results: Maximum number of results to return

        Returns:
            List of TaxonomyMatch objects
        """
        if not query or len(query) < 2:
            return []

        params = {
            "db": "taxonomy",
            "term": query,
            "retmode": "json",
            "retmax": max_results,
        }

        try:
            response = self.session.get(self.ESEARCH_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            id_list = data.get("esearchresult", {}).get("idlist", [])
            if not id_list:
                return []

            return self._get_summaries(id_list)
        except requests.exceptions.RequestException:
            return []

    def _get_summaries(self, tax_ids: List[str]) -> List[TaxonomyMatch]:
        """Get taxonomy summaries for a list of tax IDs."""
        if not tax_ids:
            return []

        params = {
            "db": "taxonomy",
            "id": ",".join(tax_ids),
            "retmode": "json",
        }

        try:
            response = self.session.get(self.ESUMMARY_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            result = data.get("result", {})
            matches = []

            for uid in result.get("uids", []):
                taxon = result.get(uid, {})
                match = TaxonomyMatch(
                    tax_id=taxon.get("taxid", 0),
                    scientific_name=taxon.get("scientificname", ""),
                    common_name=taxon.get("commonname", ""),
                    rank=taxon.get("rank", ""),
                    division=taxon.get("division", ""),
                )
                matches.append(match)

            return matches
        except requests.exceptions.RequestException:
            return []


class WikidataClient:
    """Client for searching Wikidata for taxa by common name."""

    SEARCH_URL = "https://www.wikidata.org/w/api.php"
    ENTITY_URL = "https://www.wikidata.org/wiki/Special:EntityData/{id}.json"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "PhyloTUI/1.0 (Python Textual App; https://github.com/lifeinadistraction/phylotui)"
            }
        )

    def search(self, query: str, max_results: int = 10) -> List[TaxonomyMatch]:
        """Search Wikidata for taxa by name.

        Args:
            query: Search term (common name)
            max_results: Maximum number of results to return

        Returns:
            List of TaxonomyMatch objects
        """
        if not query or len(query) < 2:
            return []

        params = {
            "action": "wbsearchentities",
            "search": query,
            "language": "en",
            "type": "item",
            "limit": max_results,
            "format": "json",
        }

        try:
            response = self.session.get(self.SEARCH_URL, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()

            search_results = data.get("search", [])
            if not search_results:
                return []

            matches = []
            for result in search_results[:max_results]:
                entity_id = result.get("id")
                if not entity_id:
                    continue

                taxon_info = self._get_taxon_info(entity_id)
                if taxon_info:
                    matches.append(taxon_info)

            return matches
        except requests.exceptions.RequestException:
            return []

    def _get_taxon_info(self, entity_id: str) -> Optional[TaxonomyMatch]:
        """Get taxon information from a Wikidata entity.

        Args:
            entity_id: Wikidata entity ID (e.g., Q7372)

        Returns:
            TaxonomyMatch if the entity is a taxon, None otherwise
        """
        try:
            url = self.ENTITY_URL.format(id=entity_id)
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()

            entity = data.get("entities", {}).get(entity_id, {})
            claims = entity.get("claims", {})

            instance_of = self._get_property_values(claims, "P31")
            if "Q16521" not in instance_of and "Q7432" not in instance_of:
                return None

            taxon_name = self._get_first_property_value(claims, "P225")
            if not taxon_name:
                return None

            taxon_common = self._get_first_property_value(claims, "P1843")

            entity_label = entity.get("labels", {}).get("en", {}).get("value", "")
            description = entity.get("descriptions", {}).get("en", {}).get("value", "")

            display_common = taxon_common or entity_label or description

            return TaxonomyMatch(
                tax_id=0,
                scientific_name=taxon_name,
                common_name=display_common,
                rank="",
                division="",
                source="wikidata",
            )
        except requests.exceptions.RequestException:
            return None

    def _get_property_values(self, claims: Dict, prop: str) -> List[str]:
        """Get all values for a property."""
        values = []
        if prop in claims:
            for claim in claims[prop]:
                snak = claim.get("mainsnak", {})
                dv = snak.get("datavalue", {})
                val = dv.get("value", {})
                if isinstance(val, dict) and "id" in val:
                    values.append(val["id"])
                elif isinstance(val, str):
                    values.append(val)
        return values

    def _get_first_property_value(self, claims: Dict, prop: str) -> Optional[str]:
        """Get the first value for a property."""
        values = self._get_property_values(claims, prop)
        return values[0] if values else None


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
        grid-size: 2 3;
        grid-columns: 1fr 35%;
        grid-rows: auto 1fr 1;
    }

    #header {
        column-span: 2;
    }

    #search-container {
        column-span: 2;
        height: auto;
        padding: 0 1;
    }

    #tree-container {
        height: 100%;
        padding: 0 1;
        border-right: solid $primary;
    }

    #details-container {
        height: 100%;
        padding: 1;
        background: $surface;
    }

    Input {
        margin: 1 0;
    }

    #results-tree {
        height: 100%;
    }

    #details {
        height: 100%;
        overflow-y: auto;
    }

    #search-results {
        width: 60%;
        height: auto;
        max-height: 50vh;
        background: $surface;
        border: solid $primary;
        border-top: none;
        padding: 1;
        display: none;
    }

    #search-results.visible {
        display: block;
    }

    #search-results-list {
        height: auto;
        max-height: 35vh;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("ctrl+l", "clear_search", "Clear"),
        ("ctrl+r", "reset_tree", "Reset"),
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
        self.search_client = NCBISearchClient()
        self.wikidata_client = WikidataClient()
        self.wikipedia_client = WikipediaClient()
        self.search_query = ""
        self.selected_node = None
        self.loaded_species = []
        self.tree_nodes = {}
        self.pending_description = None
        self.search_matches: List[TaxonomyMatch] = []
        self.awaiting_selection = False
        self.common_names: Dict[int, str] = {}

    def compose(self) -> ComposeResult:
        """Create child widgets."""
        yield Header()

        with Container(id="search-container"):
            yield Input(
                placeholder="Search species (e.g., human, mouse, e.coli)...",
                id="search-input",
            )

        yield Container(
            ListView(id="search-results-list"),
            Static("Select a match:", id="search-results-label"),
            id="search-results",
        )

        with Container(id="tree-container"):
            yield Tree("Tree of Life", id="results-tree")

        with Container(id="details-container"):
            yield Static("Select a node to view details", id="details")

        yield Static("Ready", id="status")

        yield Footer()

    def on_mount(self) -> None:
        """Handle mount event - load default taxon."""
        self.title = "NCBI Tree of Life"
        self.sub_title = "Explore taxonomic relationships"

        search_input = self.query_one("#search-input", Input)
        search_input.focus()

        self.load_taxon("9606")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle search submission."""
        query = event.value.strip()
        if not query:
            return

        resolved = self.client.resolve_common_name(query)
        if resolved != query:
            self.update_status(f"Resolved '{query}' to '{resolved}'...")
            self.load_taxon(resolved, common_name=query)
            return

        self.update_status(f"Searching NCBI for '{query}'...")
        self.search_taxonomy(query)

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes - cancel any pending search."""
        pass

    def search_taxonomy(self, query: str) -> None:
        """Search NCBI taxonomy (runs in thread to avoid blocking)."""
        import threading

        def fetch():
            matches = self.search_client.search(query)
            self.call_next(self.on_ncbi_search_results, query, matches)

        thread = threading.Thread(target=fetch, daemon=True)
        thread.start()

    def search_wikidata(self, query: str) -> None:
        """Search Wikidata as fallback (runs in thread to avoid blocking)."""
        import threading

        def fetch():
            matches = self.wikidata_client.search(query)
            self.call_next(self._on_wikidata_results, query, matches)

        thread = threading.Thread(target=fetch, daemon=True)
        thread.start()

    def _on_wikidata_results(self, query: str, matches: List[TaxonomyMatch]) -> None:
        """Handle Wikidata search results."""
        self.on_search_results(query, matches, "wikidata")

    def on_ncbi_search_results(self, query: str, matches: List[TaxonomyMatch]) -> None:
        """Handle NCBI search results."""
        input_widget = self.query_one("#search-input", Input)
        if input_widget.value.strip() != query:
            return

        if matches:
            self.on_search_results(query, matches, "ncbi")
        else:
            self.update_status(f"No NCBI results. Searching Wikidata for '{query}'...")
            self.search_wikidata(query)

    def on_search_results(
        self, query: str, matches: List[TaxonomyMatch], source: str = "ncbi"
    ) -> None:
        """Handle search results."""
        input_widget = self.query_one("#search-input", Input)
        if input_widget.value.strip() != query:
            return

        self.search_matches = matches

        if not matches:
            self.update_status(f"No results found for: '{query}'")
            return

        if len(matches) == 1:
            self.select_match(matches[0])
        else:
            self.show_selection_modal(matches)

    def show_selection_modal(self, matches: List[TaxonomyMatch]) -> None:
        """Show modal for user to select from multiple matches."""
        self.update_status(f"Found {len(matches)} matches. Select one:")

        container = self.query_one("#search-results")
        container.remove_class("hidden")
        container.add_class("visible")

        label = self.query_one("#search-results-label", Static)
        label.update(f"[b]Select a match for your search ({len(matches)} found):[/b]")

        list_view = self.query_one("#search-results-list", ListView)
        list_view.clear()

        for i, match in enumerate(matches):
            common = f" ({match.common_name})" if match.common_name else ""
            rank = f"[dim][{match.rank}][/dim]" if match.rank else ""
            source = (
                f"[yellow]{match.source_label}[/yellow]"
                if match.source == "wikidata"
                else ""
            )
            label = f"{match.scientific_name}{common} {rank} {source}"
            list_view.append(ListItem(Static(label), id=f"match-{i}"))

        list_view.focus()
        self.awaiting_selection = True

    def on_key(self, event) -> None:
        """Handle key events for selection."""
        if not self.awaiting_selection:
            return

        if event.key == "escape":
            self.hide_selection_modal()
        elif event.key.isdigit():
            idx = int(event.key) - 1
            if 0 <= idx < len(self.search_matches):
                self.select_match(self.search_matches[idx])

    def on_list_view_selected(self, event) -> None:
        """Handle ListView selection."""
        if not self.awaiting_selection:
            return
        if hasattr(event, "item") and event.item.id:
            idx = int(event.item.id.replace("match-", ""))
            if 0 <= idx < len(self.search_matches):
                self.select_match(self.search_matches[idx])

    def hide_selection_modal(self) -> None:
        """Hide the selection modal."""
        self.awaiting_selection = False
        container = self.query_one("#search-results")
        container.remove_class("visible")
        container.add_class("hidden")
        list_view = self.query_one("#search-results-list", ListView)
        list_view.clear()
        self.update_status("Ready")

    def select_match(self, match: TaxonomyMatch) -> None:
        """Select a taxonomy match and load it."""
        self.hide_selection_modal()
        input_widget = self.query_one("#search-input", Input)
        input_widget.value = ""

        self.update_status(f"Loading {match.display_name}...")
        if match.tax_id > 0:
            self.load_taxon(str(match.tax_id))
        else:
            common = match.common_name if match.source == "wikidata" else ""
            self.load_taxon(match.scientific_name, common_name=common)

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        """Handle tree node selection."""
        node = event.node
        if node.data:
            self.selected_node = node.data
            self.update_details_for_node(node.data)
            self.fetch_wikipedia_description(node.data)

    def action_clear_search(self) -> None:
        """Clear the search input."""
        search_input = self.query_one("#search-input", Input)
        search_input.value = ""
        self.search_matches = []
        self.awaiting_selection = False
        try:
            container = self.query_one("#search-results")
            container.remove_class("visible")
            container.add_class("hidden")
        except Exception:
            pass

    @work(exclusive=True)
    async def load_taxon(self, taxon_query: str, common_name: str = "") -> None:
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
                    if common_name:
                        self.common_names[tax_id] = common_name

            self.build_unified_tree()
            self.expand_all_nodes()

            species_count = len(self.loaded_species)
            species_names = self.get_species_names()
            if species_count <= 3:
                name_str = species_names[0] if species_names else ""
            else:
                name_str = f"{species_names[0]}, {species_names[1]}..."
            self.update_status(f"Loaded {species_count} species: {name_str}")

        except Exception as e:
            self.update_status(f"Error: {str(e)}")

    def get_species_names(self) -> List[str]:
        """Get list of loaded species names."""
        return [
            s.get("taxonomy", {})
            .get("current_scientific_name", {})
            .get("name", "Unknown")
            for s in self.loaded_species
        ]

    def action_reset_tree(self) -> None:
        """Reset the tree to initial state."""
        self.loaded_species = []
        self.tree_nodes = {}
        self.common_names = {}
        self.selected_node = None
        tree = self.query_one("#results-tree", Tree)
        tree.clear()
        details = self.query_one("#details", Static)
        details.update("Select a node to view details")
        self.update_status("Tree cleared. Search to add species.")

    def expand_all_nodes(self) -> None:
        """Expand all nodes in the tree."""
        tree = self.query_one("#results-tree", Tree)
        for node_key in self.tree_nodes:
            self.tree_nodes[node_key].expand()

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
                if rank_name == "species":
                    continue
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
                    "report": species,
                }
            )
            all_lineage_data.append(lineage_data)

        if not all_lineage_data:
            return

        root_node = tree.root
        root_node.expand()

        for lineage in all_lineage_data:
            parent_node = root_node

            for level in lineage:
                tax_id = level["tax_id"]
                name = level["name"]
                rank = level["rank"]
                is_species = level.get("is_species", False)
                report = level.get("report")

                node_key = str(tax_id)

                if node_key in self.tree_nodes:
                    parent_node = self.tree_nodes[node_key]
                else:
                    if is_species:
                        common = self.common_names.get(tax_id, "")
                        if common:
                            label = f"[bold green]●[/bold green] {name} ({common})"
                        else:
                            label = f"[bold green]●[/bold green] {name}"
                    else:
                        label = f"○ {name}"

                    new_node = parent_node.add(
                        label,
                        data={
                            "tax_id": tax_id,
                            "rank": rank,
                            "is_species": is_species,
                            "report": report,
                            "name": name,
                        },
                    )
                    self.tree_nodes[node_key] = new_node
                    parent_node = new_node

    def update_details_for_node(self, node_data: Dict[str, Any]) -> None:
        """Update details panel for a selected node."""
        details = self.query_one("#details", Static)

        name = node_data.get("name", "Unknown")
        tax_id = node_data.get("tax_id", "N/A")
        rank = node_data.get("rank", "N/A")
        is_species = node_data.get("is_species", False)
        report = node_data.get("report")

        if report:
            tax = report.get("taxonomy", {})
            common_name = tax.get("curator_common_name", "N/A")

            classification = tax.get("classification", {})
            lineage_parts = []
            for rank_name in self.LINEAGE_ORDER:
                if rank_name in classification:
                    lineage_parts.append(classification[rank_name].get("name", ""))

            lineage_str = " → ".join(lineage_parts) if lineage_parts else "N/A"

            details_text = f"""[bold]{name}[/bold]
[dim]{"─" * len(name)}[/dim]

[yellow]TaxID:[/yellow] {tax_id}
[yellow]Rank:[/yellow] {rank.upper()}
[yellow]Common:[/yellow] {common_name}

[yellow]Lineage:[/yellow]
[dim]{lineage_str}[/dim]"""
        else:
            details_text = f"""[bold]{name}[/bold]
[dim]{"─" * len(name)}[/dim]

[yellow]TaxID:[/yellow] {tax_id}
[yellow]Rank:[/yellow] {rank.upper()}

[dim]No additional details available[/dim]"""

        details.update(details_text)

    def update_status(self, message: str) -> None:
        """Update the status bar message."""
        try:
            status = self.query_one("#status", Static)
            status.update(message)
        except Exception:
            pass

    def fetch_wikipedia_description(self, node_data: Dict[str, Any]) -> None:
        """Fetch Wikipedia description for a node (runs in thread to avoid blocking)."""
        import threading

        name = node_data.get("name", "")
        if not name:
            return

        def fetch():
            description, found = self.wikipedia_client.get_description(name)
            self.call_next(self.on_wikipedia_fetched, node_data, description, found)

        thread = threading.Thread(target=fetch, daemon=True)
        thread.start()

    def on_wikipedia_fetched(
        self, node_data: Dict[str, Any], description: Optional[str], found: bool
    ) -> None:
        """Handle Wikipedia description fetch result."""
        if self.selected_node != node_data:
            return

        self.append_wikipedia_to_details(description, found)

    def append_wikipedia_to_details(self, description: str, found: bool) -> None:
        """Append Wikipedia description to details panel."""
        details = self.query_one("#details", Static)
        current_content = details.content

        separator = "\n\n[yellow]─── Wikipedia ───[/yellow]\n"
        if found:
            description_formatted = f"[dim]{description}[/dim]"
        else:
            description_formatted = f"[dim italic]{description}[/dim]"

        details.update(current_content + separator + description_formatted)


if __name__ == "__main__":
    app = NCBITaxonomyApp()
    app.run()
