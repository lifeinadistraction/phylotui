#!/usr/bin/env python3
"""
NCBI Tree of Life Application

A small application to display taxonomic information from NCBI using their Datasets API.
"""

import requests
import json
import sys
from typing import Dict, List, Optional, Any


class NCBITaxonomyClient:
    """Client for interacting with NCBI Datasets Taxonomy API."""

    def __init__(self, base_url: str = "https://api.ncbi.nlm.nih.gov/datasets/v2"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update(
            {"Accept": "application/json", "Content-Type": "application/json"}
        )

    def get_taxonomy_metadata(self, taxons: List[str]) -> Dict[str, Any]:
        """
        Get taxonomy metadata for given taxon IDs or names.

        Args:
            taxons: List of taxon IDs (integers as strings) or names

        Returns:
            Dictionary containing taxonomy metadata
        """
        endpoint = f"{self.base_url}/taxonomy"
        payload = {"taxons": taxons}

        try:
            response = self.session.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching taxonomy metadata: {e}")
            return {}

    def get_taxonomy_data_report(self, taxons: List[str]) -> Dict[str, Any]:
        """
        Get taxonomy data report for given taxon IDs or names.

        Args:
            taxons: List of taxon IDs (integers as strings) or names

        Returns:
            Dictionary containing taxonomy data report
        """
        endpoint = f"{self.base_url}/taxonomy/dataset_report"
        payload = {"taxons": taxons}

        try:
            response = self.session.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching taxonomy data report: {e}")
            return {}

    def get_related_ids(
        self, tax_id: int, include_lineage: bool = False
    ) -> Dict[str, Any]:
        """
        Get child nodes and optionally parent nodes for a given taxon.

        Args:
            tax_id: NCBI Taxonomy ID
            include_lineage: Whether to include parent nodes in the response

        Returns:
            Dictionary containing related taxonomy IDs
        """
        endpoint = f"{self.base_url}/taxonomy/taxon/{tax_id}/related_ids"
        params = {"include_lineage": str(include_lineage).lower()}

        try:
            response = self.session.get(endpoint, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching related IDs: {e}")
            return {}

    def get_filtered_subtree(self, taxons: List[str]) -> Dict[str, Any]:
        """
        Get a filtered taxonomic subtree including parent and child nodes.

        Args:
            taxons: List of taxon IDs (integers as strings) or names

        Returns:
            Dictionary containing filtered subtree data
        """
        endpoint = f"{self.base_url}/taxonomy/filtered_subtree"
        payload = {"taxons": taxons}

        try:
            response = self.session.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching filtered subtree: {e}")
            return {}


def format_taxonomy_info(taxonomy_data: Dict[str, Any]) -> None:
    """
    Format and display taxonomy information.

    Args:
        taxonomy_data: Dictionary containing taxonomy data
    """
    if not taxonomy_data or "taxonomy_nodes" not in taxonomy_data:
        print("No taxonomy data available")
        return

    nodes = taxonomy_data["taxonomy_nodes"]

    print("\n=== NCBI Taxonomy Information ===")
    for node in nodes:
        # Handle different response formats
        if "taxonomy" in node:
            tax_info = node["taxonomy"]
            print(f"TaxID: {tax_info.get('tax_id', 'N/A')}")
            print(f"Scientific Name: {tax_info.get('organism_name', 'N/A')}")
            print(f"Rank: {tax_info.get('rank', 'N/A')}")
            print(f"Parent TaxID: {tax_info.get('parent_tax_id', 'N/A')}")
            lineage = tax_info.get("lineage", [])
            if lineage:
                print(f"Lineage Length: {len(lineage)} taxa")
            children = tax_info.get("children", [])
            if children:
                print(f"Immediate Children: {len(children)} taxa")
        else:
            # Fallback for other formats
            print(f"TaxID: {node.get('tax_id', 'N/A')}")
            print(
                f"Scientific Name: {node.get('orgname', node.get('scientific_name', 'N/A'))}"
            )
            print(f"Rank: {node.get('rank', 'N/A')}")
            print(f"Parent TaxID: {node.get('parent_tax_id', 'N/A')}")
        print("-" * 40)


def display_taxonomy_tree(taxonomy_data: Dict[str, Any], indent: int = 0) -> None:
    """
    Recursively display taxonomy tree structure.

    Args:
        taxonomy_data: Dictionary containing taxonomy data
        indent: Current indentation level
    """
    if not taxonomy_data or "taxonomy_nodes" not in taxonomy_data:
        return

    nodes = taxonomy_data["taxonomy_nodes"]
    prefix = "  " * indent

    for node in nodes:
        # Handle different response formats
        if "taxonomy" in node:
            tax_info = node["taxonomy"]
            tax_id = tax_info.get("tax_id", "N/A")
            orgname = tax_info.get("organism_name", "N/A")
            rank = tax_info.get("rank", "N/A")
        else:
            tax_id = node.get("tax_id", "N/A")
            orgname = node.get("orgname", node.get("scientific_name", "N/A"))
            rank = node.get("rank", "N/A")

        print(f"{prefix}{orgname} ({rank}) [TaxID: {tax_id}]")

        # Recursively display children if available
        children = []
        if "taxonomy" in node:
            children = node["taxonomy"].get("children", [])
        elif "children" in node:
            children = node["children"]

        if children:
            # For simplicity, we'll just show the count of children
            print(f"{prefix}  └── {len(children)} child taxon(s)")


def main():
    """Main function to run the NCBI Tree of Life application."""
    print("NCBI Tree of Life Explorer")
    print("=" * 30)

    # Initialize the client
    client = NCBITaxonomyClient()

    # Example: Get information for Homo sapiens (human)
    example_taxon = "9606"  # NCBI Taxonomy ID for Homo sapiens

    print(f"\nFetching information for taxon ID: {example_taxon} (Homo sapiens)")

    # Get taxonomy metadata
    metadata = client.get_taxonomy_metadata([example_taxon])
    if metadata:
        format_taxonomy_info(metadata)

    # Get taxonomy data report
    print("\nFetching taxonomy data report...")
    data_report = client.get_taxonomy_data_report([example_taxon])
    if data_report:
        print("Taxonomy Data Report retrieved successfully")
        # Show first few items if available
        if "reports" in data_report:
            reports = data_report["reports"]
            print(f"Found {len(reports)} report(s)")
            for i, report in enumerate(reports[:2]):  # Show first 2 reports
                if "taxonomy" in report:
                    tax_info = report["taxonomy"]
                    print(
                        f"  Report {i + 1}: {tax_info.get('current_scientific_name', {}).get('name', 'N/A')} "
                        f"(TaxID: {tax_info.get('tax_id', 'N/A')})"
                    )
                else:
                    print(f"  Report {i + 1}: {report}")

    # Get related IDs (children)
    print("\nFetching child taxa...")
    related = client.get_related_ids(9606, include_lineage=False)
    if related and "taxonomy_nodes" in related:
        children = related["taxonomy_nodes"]
        print(f"Found {len(children)} immediate child taxon(s)")
        for i, child in enumerate(children[:5]):  # Show first 5 children
            # Handle different response formats
            if "taxonomy" in child:
                tax_info = child["taxonomy"]
                orgname = tax_info.get("organism_name", "N/A")
                tax_id = tax_info.get("tax_id", "N/A")
                rank = tax_info.get("rank", "N/A")
            else:
                orgname = child.get("orgname", child.get("scientific_name", "N/A"))
                tax_id = child.get("tax_id", "N/A")
                rank = child.get("rank", "N/A")

            print(f"  Child {i + 1}: {orgname} (TaxID: {tax_id}, Rank: {rank})")

    # Get filtered subtree
    print("\nFetching filtered subtree...")
    subtree = client.get_filtered_subtree([example_taxon])
    if subtree:
        print("Filtered subtree retrieved successfully")
        display_taxonomy_tree(subtree)

    print("\nDone!")


if __name__ == "__main__":
    main()
