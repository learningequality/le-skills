#!/usr/bin/env python3
"""
Explore and export Figma designs.

Usage:
    figma-explore.py list <file_url_or_key>
    figma-explore.py export <file_url_or_key> <node_id> [--output PATH] [--scale SCALE]

Examples:
    figma-explore.py list "https://figma.com/design/ABC123/MyDesign"
    figma-explore.py list ABC123
    figma-explore.py export ABC123 1:234 --output ./login-screen.png
    figma-explore.py export ABC123 1:234 --scale 2

Environment:
    FIGMA_TOKEN - Personal access token from Figma account settings
                  To create a token:
                  1. Go to figma.com and log in
                  2. Click your profile icon > Settings
                  3. Scroll to "Personal access tokens"
                  4. Click "Generate new token"
                  5. Export as: export FIGMA_TOKEN="your-token-here"
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional


FIGMA_API_BASE = "https://api.figma.com/v1"


def get_token() -> str:
    """Get Figma API token from environment."""
    token = os.environ.get("FIGMA_TOKEN")
    if not token:
        print("Error: FIGMA_TOKEN environment variable not set.", file=sys.stderr)
        print("", file=sys.stderr)
        print("To create a token:", file=sys.stderr)
        print("  1. Go to figma.com and log in", file=sys.stderr)
        print("  2. Click your profile icon > Settings", file=sys.stderr)
        print("  3. Scroll to 'Personal access tokens'", file=sys.stderr)
        print("  4. Click 'Generate new token'", file=sys.stderr)
        print("  5. Export as: export FIGMA_TOKEN=\"your-token-here\"", file=sys.stderr)
        sys.exit(1)
    return token


def extract_file_key(file_url_or_key: str) -> str:
    """Extract file key from a Figma URL or return as-is if already a key."""
    # Match various Figma URL formats:
    # https://www.figma.com/file/FILEKEY/...
    # https://www.figma.com/design/FILEKEY/...
    # https://figma.com/file/FILEKEY/...
    patterns = [
        r"figma\.com/(?:file|design)/([a-zA-Z0-9]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, file_url_or_key)
        if match:
            return match.group(1)

    # Assume it's already a file key
    return file_url_or_key


def api_request(endpoint: str, token: str) -> dict:
    """Make a request to the Figma API."""
    url = f"{FIGMA_API_BASE}{endpoint}"
    req = urllib.request.Request(url, headers={"X-Figma-Token": token})

    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        print(f"Error: Figma API returned {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"Error: Could not connect to Figma API: {e.reason}", file=sys.stderr)
        sys.exit(1)


def find_frames(node: dict, page_name: str = "", depth: int = 0) -> list:
    """Recursively find all frames/components in a document tree."""
    frames = []
    node_type = node.get("type", "")
    node_name = node.get("name", "Unnamed")
    node_id = node.get("id", "")

    # Track page name for context
    if node_type == "CANVAS":
        page_name = node_name

    # Include frames, components, and component sets (but not deeply nested ones)
    if node_type in ("FRAME", "COMPONENT", "COMPONENT_SET") and depth <= 2:
        frames.append({
            "id": node_id,
            "name": node_name,
            "type": node_type,
            "page": page_name,
        })

    # Recurse into children
    for child in node.get("children", []):
        frames.extend(find_frames(child, page_name, depth + 1))

    return frames


def list_frames(file_key: str, token: str) -> None:
    """List all top-level frames in a Figma file."""
    data = api_request(f"/files/{file_key}?depth=2", token)

    document = data.get("document", {})
    file_name = data.get("name", "Unknown")

    print(f"File: {file_name}")
    print(f"Key: {file_key}")
    print()

    frames = find_frames(document)

    if not frames:
        print("No frames found.")
        return

    # Group by page
    pages = {}
    for frame in frames:
        page = frame["page"]
        if page not in pages:
            pages[page] = []
        pages[page].append(frame)

    for page_name, page_frames in pages.items():
        print(f"## {page_name}")
        for frame in page_frames:
            type_indicator = ""
            if frame["type"] == "COMPONENT":
                type_indicator = " [component]"
            elif frame["type"] == "COMPONENT_SET":
                type_indicator = " [component set]"
            print(f"  - {frame['name']}{type_indicator}")
            print(f"    ID: {frame['id']}")
        print()


def export_frame(file_key: str, node_id: str, token: str,
                 output: Optional[str] = None, scale: float = 1.0) -> str:
    """Export a specific frame as PNG."""
    # URL-encode the node ID (contains colons)
    encoded_id = urllib.parse.quote(node_id, safe="")

    # Request image URL from Figma
    data = api_request(
        f"/images/{file_key}?ids={encoded_id}&format=png&scale={scale}",
        token
    )

    images = data.get("images", {})
    image_url = images.get(node_id)

    if not image_url:
        print(f"Error: Could not get image for node {node_id}", file=sys.stderr)
        print(f"Response: {data}", file=sys.stderr)
        sys.exit(1)

    # Download the image
    if output is None:
        # Generate filename from node ID
        safe_id = node_id.replace(":", "-")
        output = f"figma_{safe_id}.png"

    try:
        urllib.request.urlretrieve(image_url, output)
    except Exception as e:
        print(f"Error downloading image: {e}", file=sys.stderr)
        sys.exit(1)

    return output


def main():
    parser = argparse.ArgumentParser(
        description="Explore and export Figma designs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # List subcommand
    list_parser = subparsers.add_parser("list", help="List frames in a Figma file")
    list_parser.add_argument("file", help="Figma file URL or key")

    # Export subcommand
    export_parser = subparsers.add_parser("export", help="Export a frame as PNG")
    export_parser.add_argument("file", help="Figma file URL or key")
    export_parser.add_argument("node_id", help="Node ID to export (e.g., 1:234)")
    export_parser.add_argument("--output", "-o", help="Output file path")
    export_parser.add_argument("--scale", "-s", type=float, default=1.0,
                               help="Scale factor (default: 1.0, use 2.0 for retina)")

    args = parser.parse_args()
    token = get_token()
    file_key = extract_file_key(args.file)

    if args.command == "list":
        list_frames(file_key, token)

    elif args.command == "export":
        output = export_frame(
            file_key=file_key,
            node_id=args.node_id,
            token=token,
            output=args.output,
            scale=args.scale
        )
        print(output)


if __name__ == "__main__":
    main()
