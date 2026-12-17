# Bootstrap público e onboarding NetBird

> **Adaptação pendente:** exemplos `astrum.go` pertencem à referência.
> Informe o domínio real NetBird e `BOOTSTRAP_SSH_USER` da imagem OCI antes
> de executar o bootstrap. Nenhuma VM foi provisionada por estas instruções.

O fluxo tem duas etapas independentes. A VM já deve existir e aceitar SSH pela
rede pública.

## 1. Preparar a VM

`playbooks/bootstrap_vm.yml` valida os parâmetros localmente, conecta pelo
endereço público, prepara o sistema, configura o usuário de operações (`yon4n`),
instala o Helix (`x86_64` ou `aarch64` detectado automaticamente com verificação
obrigatória de SHA-256) e cria a conta dedicada `ansible` com drop-in SSH em
`/etc/ssh/sshd_config.d/`.

Para execução *headless* (CLI, CI ou Semaphore), grave o hash SHA-512 da senha
`sudo` do usuário de operações em `inventory/vault/bootstrap_vm.yml`:

```bash
openssl passwd -6
uv run ansible-vault edit inventory/vault/bootstrap_vm.yml --vault-password-file .vault_pass
```

Obtenha a chave pública de host Ed25519 (`/etc/ssh/ssh_host_ed25519_key.pub`)
pelo console autenticado do provedor ou pelo provisionamento da VM. O playbook
grava essa chave localmente antes de abrir a conexão SSH e exige que o servidor
apresente a chave fornecida.

Exemplo de execução não interativa:

```bash
BOOTSTRAP_VM_NAME=novo-host \
BOOTSTRAP_PUBLIC_ADDRESS=203.0.113.50 \
BOOTSTRAP_SSH_HOST_PUBLIC_KEY="$(< ./novo-host-ssh_host_ed25519_key.pub)" \
BOOTSTRAP_SSH_USER=ubuntu \
BOOTSTRAP_SSH_PRIVATE_KEY_FILE=~/.ssh/oci_vps \
ANSIBLE_AUTOMATION_PUBLIC_KEY="$(< ~/.ssh/ansible_ed25519.pub)" \
ansible-playbook playbooks/bootstrap_vm.yml --vault-password-file .vault_pass
```

*(Caso queira digitar uma senha avulsa manualmente no terminal sem usar o hash
do Vault, adicione `BOOTSTRAP_INTERACTIVE_PASSWORD=true`.)*

## 2. Registrar no NetBird

Após o `terraform apply` explícito, `just inventory` na raiz pode gerar
`inventory/onboarding.generated.yml` usando os IPs públicos do state. Revise
os IPs contra as VMs recém-criadas. Também é possível adicionar o host
temporariamente em `inventory/onboarding.yml`. O exemplo abaixo é **ilustrativo**
(o IP TEST-NET não é acessível):

```yaml
all:
  hosts:
    novo-host:
      ansible_host: 203.0.113.50
      netbird_expected_fqdn: novo-host.astrum.go
  children:
    onboarding:
      hosts:
        novo-host:
```

Para este ambiente NetBird Cloud, o domínio confirmado por um peer existente
é `netbird.cloud`; `inventory/group_vars/onboarding/vars.yml` o configura.
`inventory/host_vars/asgard.yml` registra `asgard.netbird.cloud` como identidade
esperada e a chave pública SSH de Asgard. A atribuição final do FQDN depende
do NetBird; em conflito de nomes, o playbook deve parar para revisão.
`onboarding_promotion_groups` é apenas uma sugestão impressa pelo playbook,
não uma promoção automática.

Crie uma setup key no painel NetBird Cloud em **Settings → Setup Keys** e
guarde-a somente em Vault local, fora do Git. No diretório `ansible/`:

```bash
uv run ansible-vault create inventory/group_vars/onboarding/vault.yml
```

No editor aberto, grave `netbird_setup_key: "valor-da-chave"` com o valor
real, sem enviá-lo por chat ou gravá-lo no inventário. Use `--ask-vault-pass`
quando executar o playbook. O arquivo `vault.yml` é ignorado pelo Git.

Execute explicitamente com o inventário auxiliar:

```bash
uv run ansible-playbook -i inventory/onboarding.generated.yml \
  playbooks/netbird.yml --limit asgard \
  --private-key "$HOME/.ssh/ansible_ed25519" --ask-vault-pass
```

Durante o registro, a setup key do Vault é gravada em arquivo temporário privado
dentro de `/root` (`0600`), usada com `no_log` e removida ao final. O FQDN
retornado por `netbird status --detail` é validado contra `netbird_expected_fqdn`
e testado via SSH + `sudo` somente leitura.

O playbook não escreve `hosts.yml` nem o inventário auxiliar. Após confirmar a
resolução do FQDN no controller, copie manualmente a entrada revisada para
`inventory/hosts.yml`, atribua os grupos corretos e remova o inventário
temporário gerado quando não precisar mais dele.

