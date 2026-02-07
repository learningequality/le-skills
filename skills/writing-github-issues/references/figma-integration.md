# Figma Design Integration

When the user provides a Figma URL (or one is referenced in a parent issue), use the `figma-explore.py` script to explore and export relevant screens:

```bash
# List all frames in the Figma file
figma-explore.py list "<figma-url>"

# Export a specific frame as PNG
figma-explore.py export "<figma-url>" "<node-id>" --output ./screenshot.png
```

**Workflow:**
1. Run `list` to see all available frames with their names and IDs
2. Identify frames relevant to the issue being written (match by name)
3. Export relevant frames using `export`
4. Include exported images in the issue (upload to GitHub or reference)

**Requires:** `FIGMA_TOKEN` environment variable (Personal Access Token from Figma account settings)
