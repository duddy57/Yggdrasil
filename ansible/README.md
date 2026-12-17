# Ansible do Yggdrasil

Este diretório adapta as roles da referência para Asgard, Niflheim e
Muspelheim como **três hosts Docker independentes** gerenciados pelo Komodo
Periphery. Swarm permanece no código como opção futura, mas não faz parte
do inventário atual nem de `site.yml`.

## Antes de conectar

1. Asgard, Niflheim e Muspelheim usam FQDNs `*.netbird.cloud` após
   onboarding validado. Revise resolução, host keys e acesso privado do
   controlador antes de executar playbooks em lote.
2. Prepare a conta SSH `ansible`, a chave privada fora do Git, sudo e as chaves
   públicas de host verificadas; veja [docs/inventory.md](docs/inventory.md).
3. Instale dependências locais com `uv sync` e as coleções de
   `requirements.yml` com `uv run ansible-galaxy collection install -r requirements.yml`.
   Use `./scripts/validate.sh` para a validação estática antes de qualquer
   execução remota.
4. Confirme capacidade **disponível**, destinos do Komodo, dados persistentes,
   backups e políticas NetBird. Não presuma que os nós de 1 GB comportam um
   serviço apenas por aparecerem no inventário.

`ansible.cfg` seleciona `inventory/hosts.yml`. Após a criação explícita das
VMs, `just inventory` na raiz lê `terraform output -json public_ips` do
state existente e cria `inventory/onboarding.generated.yml` (local, ignorado,
modo `0600`). **Não** executa `terraform apply`, não substitui um arquivo
gerado existente e não promove hosts ao inventário permanente. Confirme que
o state corresponde às VMs recém-criadas; o output contém apenas IPs públicos,
não host keys, domínio/FQDN/IP NetBird ou credenciais. O inventário auxiliar
`inventory/onboarding.yml` continua disponível para edição manual. Use sempre
`-i` explícito no onboarding. Segredos ficam fora do Git ou em Ansible Vault;
nunca os copie do ambiente de referência.

## Fluxo operacional

| Etapa | Entrada | Observação |
|---|---|---|
| Nova VM | `playbooks/bootstrap_vm.yml` | Exige revisão dos parâmetros e acesso público temporário. Não é executado por `site.yml`. |
| NetBird | `playbooks/netbird.yml -i inventory/onboarding.generated.yml` (ou `onboarding.yml`) | Complete domínio/FQDN esperado, grupos e Vault antes de executar. Promova manualmente após validar SSH privado. |
| Base | `playbooks/site.yml` | Aplica `common` e Docker; não instala Periphery nem modifica firewall. |
| Swap dos micros | `playbooks/swap.yml --limit <host>` | Cria arquivo de 3 GiB somente em Niflheim/Muspelheim, com preflight de disco/filesystem; não participa de `site.yml`. Veja [docs/swap.md](docs/swap.md). |
| Alloy | `playbooks/alloy_config.yml` | Prepara um perfil mínimo em `/etc/alloy/conf.d` e diretório de dados nos hosts do grupo `alloy`; o container é implantado separadamente pelo Komodo. Veja [docs/alloy.md](docs/alloy.md). |
| Komodo | `playbooks/periphery.yml` | Instala/configura Periphery com Core acessível pela rede privada; requer credenciais próprias. Veja [docs/periphery.md](docs/periphery.md). |
| Volumes | `playbooks/volumes.yml --limit <host>` | Revise persistência e backup antes de provisionar. |
| Firewall | `playbooks/firewall.yml` | **Não executar ainda:** políticas herdadas precisam ser revisadas para cada host e interface; veja [docs/firewall.md](docs/firewall.md). |

Em VM nova, forneça `BOOTSTRAP_SSH_USER` conforme a imagem OCI escolhida
(por exemplo, `ubuntu` ou `opc`); não há usuário padrão universal. Os exemplos
de ZeroByte ainda contêm nomes `asteri-*` da referência e **não estão migrados**
para estes servidores. Revise-os individualmente antes de qualquer uso.

O Komodo Core roda em Asgard: após o NetBird conectar Asgard, confirme seu
endereço privado e a porta WebSocket real do Core. Só então configure
`periphery_core_address` e `periphery_core_host` para todos os nós, mantendo a
chave de onboarding no Vault. O output Terraform **não** conhece o IP NetBird.
Os Compose privados do Core e de Prometheus/Loki/Tempo/Grafana ainda dependem
de segredos, capacidade livre e deploy separados; veja
[docs/servicos-centrais.md](docs/servicos-centrais.md).

Os playbooks `playbooks/swarm*.yml`, `playbooks/swarm/` e
`playbooks/destructive/swarm_decommission.yml` foram preservados como referência,
mas não devem ser usados para estes três hosts independentes. O Komodo pode
gerenciar stacks Compose em cada servidor sem Swarm. Não aplique Terraform,
playbooks em máquinas reais ou deploy sem autorização explícita.
