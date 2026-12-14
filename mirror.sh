#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p site
# Keep original links in the working mirror for subsequent crawls.
# Convert links only in a separate final export, after the crawl is complete.
# Reject query URLs to avoid session/calendar crawl loops.
timeout --signal=INT --kill-after=30s 160m wget --recursive --level=inf --timestamping --page-requisites --adjust-extension --no-parent --no-host-directories --wait=1 --timeout=30 --tries=2 --directory-prefix=site --reject-regex='[?]' --no-verbose https://www.araldina.it/
