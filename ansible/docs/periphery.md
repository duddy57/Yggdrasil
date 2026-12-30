# Operações do Periphery

O único ponto de entrada é `playbooks/periphery.yml`, operando sobre o grupo
`periphery` em `inventory/hosts.yml`. A variável `periphery_operation` aceita
`install`, `upgrade`, `configure`, `reonboard` ou `remove`.

## Migrar a conexão do Core para a VPN

A operação `configure` troca somente `core_address` no arquivo atual, preservando
a identidade e as demais configurações do agente. Antes de alterar qualquer
servidor, testa a porta TCP do Core a partir de todos os hosts do grupo
`periphery`; depois aplica e reinicia um agente por vez, aguardando confirmação
de login no Core. Não precisa carregar a chave do Vault.

O endpoint privado em `inventory/group_vars/periphery.yml` aponta para
`ws://100.125.232.245:9120`, com preflight TCP antes de `install`,
`configure` e `reonboard`. Verifique o IP NetBird de Asgard e a ACL antes
de executar; o arquivo herdado em `inventory/policy_examples/periphery.yml`
**não** é `group_vars` ativo. Instalações novas fazem conexão outbound ao Core
e vinculam o listener local a `127.0.0.1`, sem publicar 8120. Configurações
antigas não são reescritas silenciosamente. A operação `configure` atualiza
o endpoint e restringe `bind_ip` a `127.0.0.1`, preservando a identidade
existente; ela reinicia somente o Periphery se houver mudança:

```bash
uv run ansible-playbook playbooks/periphery.yml -e periphery_operation=configure
```

## Segurança e credenciais (Ansible Vault)

- A role **não executa** o script remoto `setup-periphery.py` nem passa chaves de
  onboarding via linha de comando (`argv`).
- O binário oficial (`x86_64` ou `aarch64`) é baixado diretamente da release
  versionada no GitHub em diretório temporário privado (`/root`) com verificação
  obrigatória de `checksum` SHA-256 (padrão fixado em `2.3.4`).
- A configuração `/etc/komodo/periphery.config.toml` é gerada diretamente pelo
  Ansible com permissão `0600` (`root:root`) e `no_log: true`.
- A chave de onboarding criada nas configurações de servidores do Komodo
  fica cifrada em `inventory/vault/periphery.yml` e é ignorada pelo Git.
  `periphery_core_address` já está no inventário, então o Vault precisa de
  apenas `periphery_vault_onboarding_key`:

```bash
EDITOR=nano uv run ansible-vault create inventory/vault/periphery.yml
```

Se o arquivo já existir, use `edit` em vez de `create`. Não envie a chave,
senha do Vault ou configuração gerada por chat.

## Instalação

```bash
uv run ansible-playbook playbooks/periphery.yml \
  -e periphery_operation=install \
  --limit asgard \
  --private-key "$HOME/.ssh/ansible_ed25519" \
  --ask-vault-pass
```

Baixa e verifica o binário oficial, gera `periphery.config.toml` (`0600`) apenas
se ausente, instala a unidade `systemd`, inicia o serviço e valida `connect_as`
contra o hostname do servidor.

## Atualização

Atualiza para a versão padrão fixada na role (`2.3.4`) ou para uma versão `X.Y.Z`
específica verificando o digest SHA-256 oficial da release (não requer senha do
Vault):

```bash
ansible-playbook playbooks/periphery.yml -e periphery_operation=upgrade
```

Para informar outra versão explicitamente:

```bash
ansible-playbook playbooks/periphery.yml \
  -e periphery_operation=upgrade \
  -e periphery_target_version=2.3.4
```

## Re-onboarding (destrutivo)

Exige chave privilegiada (`O-` ou `O_`) no Vault e confirmação explícita:

```bash
ansible-playbook playbooks/periphery.yml \
  -e periphery_operation=reonboard \
  -e komodo_confirm_reonboarding=true \
  --vault-password-file .vault_pass
```

Faz backup da identidade atual em `/etc/komodo/reonboard-backups/` (`0700` /
`0600`), remove as chaves antigas, recria a configuração, reinicia o serviço e
confirma o login no Komodo Core.

## Remoção (destrutiva)

```bash
ansible-playbook playbooks/periphery.yml \
  -e periphery_operation=remove \
  -e periphery_confirm_remove=true
```

Para e desabilita o serviço, remove o binário e apaga a configuração e chaves
locais (preservando backups anteriores em `/etc/komodo/reonboard-backups/`).
