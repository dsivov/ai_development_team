#!/bin/bash
# Build the CR-003 Luna Integration Proposal PDF
# Requires: pandoc, xelatex, Liberation Sans/Mono fonts

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Building CR-003 Luna Integration Proposal PDF..."

pandoc proposal_luna_integration.md \
  --template=proposal_template.tex \
  --metadata-file=proposal_metadata.yaml \
  --pdf-engine=xelatex \
  --toc \
  --toc-depth=2 \
  --number-sections \
  --highlight-style=tango \
  -o CR-003_Luna_Context_Graph_Integration_Proposal.pdf

echo "Done! Output: $SCRIPT_DIR/CR-003_Luna_Context_Graph_Integration_Proposal.pdf"
