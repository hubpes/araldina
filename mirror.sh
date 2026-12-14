#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p site
wget --mirror --page-requisites --convert-links --adjust-extension --no-parent --no-host-directories --wait=1 --timeout=30 --tries=2 --directory-prefix=site --reject-regex='[?&](booking|session|token)=' https://www.araldina.it/
echo "Mirror downloaded to site/. Review pages, links, forms and external assets before publishing."
