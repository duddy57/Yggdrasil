# Alloy em cada nó NetBird

O grupo `alloy` inclui Asgard, Muspelheim, Niflheim e Midgard. O playbook
`playbooks/alloy_config.yml` **não instala nem inicia** o Alloy: cria
`/etc/alloy/conf.d`, `/var/lib/alloy/data`, remove o perfil legado
`node-base.alloy` (quando presente) e copia os arquivos modulares de
`observabilidade/alloy/` para o host. Execute-o somente depois de promover e
validar o acesso privado a cada nó.

## Arquivos gerenciados

- **Todos os nós do grupo `alloy`:**
  - `outputs.alloy` (saídas `loki.write` e `prometheus.remote_write`)
  - `metrics-host.alloy` (métricas do host via exporter Unix)
  - `metrics-cAdvisor.alloy` (métricas de containers Docker)
  - `logs-docker.alloy` (logs de containers Docker, com drop `older_than = 24h`)
  - `logs-journal.alloy` (logs do `systemd-journald`, exige mounts `/run`,
    `/var/log/journal` e `/etc/machine-id` em somente leitura)
  - `logs-syslog.alloy` (listeners internos `1514` RFC3164 e `1515` raw em
    TCP/UDP; nenhuma porta é publicada no host por padrão)
- **Apenas `asgard` (`alloy_config_extra_files`):**
  - `metrics-traefik.alloy` (scrape de `traefik:8082/metrics` na rede externa
    `alloy-asgard_default` configurada em `composes/core/minio-https.compose.yml`)

O arquivo `observabilidade/alloy/config.alloy` é um perfil monolítico legado e
**não** é copiado pelo playbook (conflitaria com os arquivos modulares). A role
remove apenas `node-base.alloy` durante a migração e continua recusando
qualquer outro arquivo `.alloy` desconhecido em `/etc/alloy/conf.d`.

## Container e variáveis no Komodo

O container é gerido pelo Komodo usando `composes/utils/alloy.compose.yml`;
nenhuma porta é publicada. O socket Docker é montado para descoberta/coleta:
**montá-lo como `:ro` não transforma a API Docker em somente leitura**,
portanto trate o container como componente privilegiado e não o exponha a
usuários não confiáveis.

Configure no ambiente de **cada host**:

- **Obrigatórias:**
  - `HOST_NAME`: nome daquele nó (ex.: `asgard`, `muspelheim`, `niflheim`, `midgard`).
  - `PROMETHEUS_REMOTE_WRITE_URL`: URL privada do Prometheus em Asgard,
    incluindo `/api/v1/write`; confirme que o receiver remote-write está ativo.
  - `LOKI_PUSH_URL`: URL privada do Loki em Asgard, incluindo
    `/loki/api/v1/push`.
- **Opcionais (com default seguro no Compose):**
  - `ALLOY_NAME`: label `collector` (padrão: `alloy-${HOST_NAME}`).
  - `DEPLOYMENT_ENVIRONMENT`: label `deployment_environment` (padrão: `homelab`).
  - `SITE`: label `site` (padrão: `yggdrasil`).
  - `ALLOY_MEMORY_LIMIT` e `ALLOY_CPU_LIMIT`: limites por nó conforme recursos
    **disponíveis**. O padrão do Compose é apenas provisório; Muspelheim e
    Niflheim têm 1 GB de RAM total, não 1 GB livre.

Não derive o endereço NetBird de Asgard do output Terraform (ele fornece
apenas IP público). Confirme a conectividade privada e as ACLs NetBird de cada
nó até Prometheus e Loki antes de subir os containers. `/var/lib/alloy/data`
guarda estado/WAL: preserve-o em atualização; inclua na política de backup se
precisar recuperar posição/filas sem ressincronização. Não são necessários
segredos no Git.

## Aplicação e validação

Valide o Compose antes do deploy com valores de teste para as variáveis:

```bash
HOST_NAME=asgard \
PROMETHEUS_REMOTE_WRITE_URL=http://127.0.0.1:9090/api/v1/write \
LOKI_PUSH_URL=http://127.0.0.1:3100/loki/api/v1/push \
docker compose -f composes/utils/alloy.compose.yml config
```

Após atualizar os arquivos em `/etc/alloy/conf.d` com
`uv run ansible-playbook playbooks/alloy_config.yml` (somente quando
autorizado), **reinicie/redeploy a stack `alloy`** no Komodo para carregar as
novas pipelines e os mounts do journald. Em **Asgard**, faça também redeploy
da stack `minio-https` depois que `alloy-asgard_default` existir, para
habilitar o scrape `traefik:8082/metrics`.

A sintaxe dos arquivos `.alloy` requer validação separada com a CLI do Alloy
(`alloy fmt` / `alloy validate`); `docker compose config` não valida
pipelines.
