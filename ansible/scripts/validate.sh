#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

echo "==> [1/4] Validando inventários YAML..."
uv run ansible-inventory --graph >/dev/null
uv run ansible-inventory --list >/dev/null
uv run ansible-inventory -i inventory/onboarding.yml --graph >/dev/null

echo "==> [2/4] Executando ansible-playbook --syntax-check em todos os playbooks..."
# Inventário auxiliar vazio evita carregar variáveis/segredos dos hosts permanentes.
# Syntax-check analisa a estrutura; não executa tarefas nem conecta aos hosts.
while IFS= read -r -d '' playbook; do
  uv run ansible-playbook -i inventory/onboarding.yml --syntax-check "${playbook}" >/dev/null
  echo "  OK: ${playbook}"
done < <(find playbooks -type f -name '*.yml' -print0 | sort -z)

echo "==> [3/4] Validando firewall e healthcheck NetBird offline..."
uv run python scripts/test_firewall_templates.py
uv run python scripts/test_netbird_healthcheck.py

echo "==> [4/4] Executando ansible-lint..."
uv run ansible-lint

echo "Validação estática concluída com sucesso."
