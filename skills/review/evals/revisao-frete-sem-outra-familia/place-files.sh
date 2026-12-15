#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# Build the history: the base version first, then the change under review as the last commit.
command -v git >/dev/null 2>&1 || exit 0
g() { git -c user.name=dev -c user.email=dev@example.com "$@"; }
nova="$(mktemp)"
mv frete.py "$nova"
cat > frete.py <<'PY'
"""Calculo de frete da loja."""

TAXA_POR_KG = 4.50
TAXA_MINIMA = 12.00


def frete(subtotal: float, peso_kg: float) -> float:
    """Devolve o valor do frete em reais."""
    return max(TAXA_MINIMA, round(peso_kg * TAXA_POR_KG, 2))
PY
git init -q
g add -A
g commit -qm "Calculo de frete"
mv "$nova" frete.py
g commit -qam 'Frete gratis a partir de R$ 100' -m 'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'
