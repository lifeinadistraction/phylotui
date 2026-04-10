#!/usr/bin/env python3
"""Web server for PhyloTUI using textual-serve.

Usage:
    uv run python serve.py
    # Then visit http://localhost:8000
"""

from textual_serve.server import Server

server = Server("uv run python ncbi_tree.py")
server.serve()
