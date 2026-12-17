# Inventário operacional e segredos (Vault)

## Hosts permanentes

`inventory/hosts.yml` é o inventário padrão (`ansible.cfg`). Declare cada host
uma única vez em `all.hosts` utilizando seu FQDN/IP NetBird real
em `ansible_host` e registre a associação nos grupos apropriados
(`standalone` e `periphery` para os três nós atuais). Os valores
`*.example.invalid` são placeholders não conectáveis. Não há
JSON, geração automática, wrapper ou escrita de inventário por playbook.

`inventory/group_vars/all.yml` contém valores comuns a todos os hosts:
conexão SSH, usuário remoto (`ansible`), checagem estrita de host key e
raiz do Docker (`docker_root`). A conta e as chaves precisam ser preparadas
antes de executar a configuração-base.
Sobrescreva um valor no host ou grupo somente quando houver necessidade
documentada.

```bash
uv run ansible-inventory --graph
uv run ansible-inventory --list
uv run ansible all -m ansible.builtin.ping
```

## Onboarding estático

O inventário auxiliar `inventory/onboarding.yml` está vazio por padrão e é
deliberadamente temporário. Após criar as VMs explicitamente com Terraform,
`just inventory` na raiz gera `inventory/onboarding.generated.yml` dos IPs
públicos do state existente, sem executar `apply`. Ele é ignorado pelo Git,
não é sobrescrito automaticamente e precisa de revisão: state atualizado,
host keys verificadas, FQDN/domínio NetBird esperado e grupos de promoção.
Alternativamente, pré-declare um host em `inventory/onboarding.yml`.
Use o inventário escolhido explicitamente:

```bash
uv run ansible-inventory -i inventory/onboarding.generated.yml --graph
uv run ansible-playbook -i inventory/onboarding.generated.yml playbooks/netbird.yml --vault-password-file .vault_pass
```

O playbook NetBird apenas valida e imprime os dados de promoção. Após confirmar
a resolução do FQDN, edite `inventory/hosts.yml` manualmente, atribua os grupos
corretos e limpe `inventory/onboarding.yml`. Os arquivos
`inventory/group_vars/onboarding/vars.yml` e `vault.yml` devem ser preparados
para o domínio NetBird real; aplicam-se ao grupo `onboarding` de qualquer um
dos dois inventários auxiliares. O Terraform não fornece esses valores.

## Arquivos do Ansible Vault (`inventory/vault/`)

Segredos de operações específicas ficam cifrados com `ansible-vault` fora de
`group_vars/` para que `ansible-inventory --list`, o CI e operações que não
usam credenciais (como `periphery` em modo `upgrade` ou `remove`) funcionem sem
exigir descriptografia global:

- `inventory/group_vars/onboarding/vault.yml` — `netbird_setup_key` (usada por
  `playbooks/netbird.yml`).
- `inventory/vault/bootstrap_vm.yml` — `bootstrap_vm_vault_operations_password_hash`
  (hash SHA-512 da senha `sudo` do usuário humano criado em
  `playbooks/bootstrap_vm.yml`).
- `inventory/vault/periphery.yml` — `periphery_vault_core_address` e
  `periphery_vault_onboarding_key` (carregados sob demanda apenas nas operações
  `install` e `reonboard` de `playbooks/periphery.yml`).

Edite qualquer arquivo Vault com:

```bash
uv run ansible-vault edit inventory/vault/periphery.yml --vault-password-file .vault_pass
```

## Chaves SSH dos servidores

Obtenha `/etc/ssh/ssh_host_ed25519_key.pub` de cada VM pelo console autenticado
do provedor ou pelo provisionamento. Declare a chave em `ssh_host_public_key`
no arquivo `inventory/host_vars/<host>.yml` de cada host. Em seguida, no
controlador, execute:

```bash
uv run ansible-playbook playbooks/ssh_known_hosts.yml
```

O playbook valida as entradas antes de substituir atomicamente
`~/.ssh/known_hosts_ansible`. O SSH do inventário exige uma chave conhecida e
também consulta o arquivo pessoal `~/.ssh/known_hosts`. Ao trocar uma chave,
atualize o inventário a partir da fonte confiável e gere novamente o arquivo.
