# Estado das funcionalidades

> Histórico da referência Astrum, **não** estado implantado do Yggdrasil.
> O inventário atual contém três hosts independentes com endereços
> `*.example.invalid`; Swarm, firewall e as políticas de serviços herdadas não
> estão habilitados. Para o fluxo atual, consulte `../README.md`.

| Estado | Funcionalidade |
|---|---|
| Preservado | Inventário YAML nativo (`inventory/hosts.yml`), grupos Swarm/standalone/periphery, `group_vars`, bootstrap comum/Docker, role NetBird, role Swarm, role Periphery, provisionamento de conta de automação e volumes bind. |
| Preservado | Segredos em Ansible Vault (`inventory/vault/*.yml` e `group_vars/onboarding/vault.yml`), `no_log` em credenciais/tokens, idempotência e confirmação dupla explícita para operações destrutivas. |
| Alterado | Padronização de idioma, contratos e estrutura: nomes de arquivos, roles e variáveis em inglês; títulos de plays/tasks, mensagens, `meta/argument_specs.yml` (nas 9 roles) e documentação em português (PT-BR). |
| Alterado | `inventory/hosts.yml` alinhado aos 7 hosts ativos com FQDNs NetBird (`*.astrum.go`) e quorum Raft ímpar de 3 managers (`asteri-is`, `asteri-m`, `asteri-mm`), com anúncio automático da interface `wt0` na role `swarm`. |
| Alterado | Hardening de `roles/periphery`: download direto do binário oficial (`x86_64`/`aarch64`) com verificação obrigatória de SHA-256, `periphery.config.toml` `0600` (`root:root`), credenciais sob demanda em `inventory/vault/periphery.yml` e eliminação do `setup-periphery.py` e `--onboarding-key` em `argv`. |
| Alterado | Hardening de `roles/bootstrap_vm` e `roles/automation_user`: execução *headless* com hash de senha em `inventory/vault/bootstrap_vm.yml`, Helix multi-arquitetura (`x86_64`/`aarch64`) com SHA-256 obrigatório, drop-in SSH em `/etc/ssh/sshd_config.d/` e eliminação de caminhos previsíveis em `/tmp` (no `ansible.cfg` e nos hosts remotos). |
| Alterado | Volumes bind encapsulados em `roles/docker_volumes` (`playbooks/volumes.yml`) e `playbooks/site.yml` adicionado como índice operacional opcional e seguro. |
| Alterado | Validação estática local e em CI (`scripts/validate.sh`, `.forgejo/workflows/validate.yml`, `.github/workflows/validate.yml`) com `ansible-lint` (`production`), `yamllint`, `--syntax-check`, validação de inventários e bloqueio de regressões ao legado ou `/tmp/`. |
| Removido | Inventário JSON de runtime, plugin/wrapper/controller, fluxo baseado em WireGuard, script remoto mutável `setup-periphery.py`, hosts desativados (`astrum-sc`, `astrum-ss`) e aliases/utilitários redundantes. |
| Implementado (não aplicado) | Role `firewall` iptables-nft, systemd, rollback e perfil inicial `asteri-c`. Requer `--limit` e `firewall_apply=true`. |
| Pendente | Eventual automação futura de promoção de onboarding; a revisão manual permanece intencional. |
