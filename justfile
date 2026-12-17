set dotenv-load

terraform-dir := "terraform/oci"
ansible-dir := "ansible"

# Inicializa os providers e o state Terraform.
terraform:
    terraform -chdir={{ terraform-dir }} init

# Cria/atualiza toda a infraestrutura OCI.
apply: terraform
    terraform -chdir={{ terraform-dir }} apply

# Exporta somente IPs do state existente; não executa init/apply nem sobrescreve inventários.
inventory:
    #!/usr/bin/env bash
    set -euo pipefail
    destination="{{ ansible-dir }}/inventory/onboarding.generated.yml"
    if [[ -e "$destination" || -L "$destination" ]]; then
        echo "Inventário já existe: $destination (remova-o explicitamente para regenerar)" >&2
        exit 1
    fi
    umask 077
    temporary="$(mktemp "{{ ansible-dir }}/inventory/.onboarding.generated.XXXXXXXX")"
    trap 'rm -f "$temporary"' EXIT
    terraform -chdir={{ terraform-dir }} output -json public_ips | uv run --project {{ ansible-dir }} python {{ ansible-dir }}/scripts/terraform_public_inventory.py > "$temporary"
    ln "$temporary" "$destination"

# Apenas mostra o plano Terraform, sem alterar recursos.
plan: terraform
    terraform -chdir={{ terraform-dir }} plan

# Remove a infraestrutura criada pelo Terraform.
down:
    terraform -chdir={{ terraform-dir }} destroy
