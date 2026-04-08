#!/usr/bin/env python3
"""
Debug script to examine NCBI API responses
"""

import requests
import json


def debug_taxonomy_api():
    """Debug the NCBI taxonomy API to understand response structure."""
    base_url = "https://api.ncbi.nlm.nih.gov/datasets/v2"
    session = requests.Session()
    session.headers.update(
        {"Accept": "application/json", "Content-Type": "application/json"}
    )

    # Test getting taxonomy metadata
    print("Testing taxonomy metadata endpoint...")
    endpoint = f"{base_url}/taxonomy"
    payload = {"taxons": ["9606"]}

    try:
        response = session.post(endpoint, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response Keys: {list(data.keys())}")
            print(json.dumps(data, indent=2)[:1000])  # First 1000 chars
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Exception: {e}")

    print("\n" + "=" * 50 + "\n")

    # Test getting taxonomy data report
    print("Testing taxonomy data report endpoint...")
    endpoint = f"{base_url}/taxonomy/dataset_report"
    payload = {"taxons": ["9606"]}

    try:
        response = session.post(endpoint, json=payload)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response Keys: {list(data.keys())}")
            print(json.dumps(data, indent=2)[:1000])  # First 1000 chars
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Exception: {e}")


if __name__ == "__main__":
    debug_taxonomy_api()
