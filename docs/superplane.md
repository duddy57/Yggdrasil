# SuperPlane no Asgard (com RabbitMQ separado)

Instalação privada via NetBird atrás do Traefik (`minio-https`) no **Asgard**.
A UI/API é acessada por `https://superplane.sperium.net` (Traefik em Asgard →
alias `superplane-app:8000` na rede Docker interna `superplane_default`), sem
publicar portas no host e sem o serviço `caddy` embutido.

- **Aplicação e Fleet Manager:** `composes/home/superplane.compose.yml` +
  `composes/home/superplane.fleet-manager.yaml` (servidor **Asgard**).
- **Banco de dados:** PostgreSQL global existente em Asgard
  (`postgres-asgard_default`, host interno `postgres:5432`).
- **Mensageria (RabbitMQ):** stack separada em
  `composes/utils/rabbitmq.compose.yml` (servidor worker **Muspelheim** ou
  **Niflheim**, vinculada apenas ao IP NetBird do worker).

## Recursos e capacidade (decisão provisória)

Meça CPU, RAM e disco **disponíveis** (`free -h`, `df -h /`) em Asgard e no
worker escolhido antes de implantar — não use apenas a capacidade total do
`README.md`. Sem inventário de uso real, a alocação abaixo permanece
**provisória**:

| Stack / Serviço | Nó | CPU (teto) | RAM (teto) | Logs |
|---|---|---|---|---|
| `superplane` / `prepare-volumes` | Asgard | `0.25` | `128m` | `3 × 20m` |
| `superplane` / `app` | Asgard | `1.0` | `1536m` | `3 × 20m` |
| `superplane` / `fleet-manager` | Asgard | `0.5` | `512m` | `3 × 20m` |
| `rabbitmq` / `rabbitmq` | Muspelheim ou Niflheim | `0.5` | `512m` | `3 × 20m` |

> [!WARNING]
> **Runners efêmeros em Asgard:** `composes/home/superplane.fleet-manager.yaml`
> define `warmCapacity: 0`, `maxCapacity: 2` e `memoryMb: 2048` por runner. Cada
> runner ativo consome memória adicional fora do teto do `fleet-manager`.
>
> **Worker de 1 GiB:** Muspelheim e Niflheim têm apenas 1 GiB de RAM total.
> Confira memória livre e swap antes de subir `rabbitmq` (`mem_limit: 512m`).

## Pré-requisitos

1. **Arquitetura das imagens:** confirme suporte `linux/arm64` para
   `ghcr.io/superplanehq/superplane:v1.2.0`,
   `ghcr.io/superplanehq/fleet-manager:v0.3.0-docker` e
   `ghcr.io/superplanehq/runner:v0.7.1` em Asgard, e compatibilidade de
   arquitetura do worker escolhido para `rabbitmq:3.8.17-management-alpine`.
2. **Banco e role no PostgreSQL global (`postgres-asgard`):** crie o banco
   `superplane` e uma role dedicada com permissões apenas nesse banco (nunca
   use as credenciais `POSTGRES_USER`/`POSTGRES_PASSWORD` administrativas).
3. **Chaves OIDC fora do Git (host Asgard):** gere a chave RSA 4096 em
   `/opt/superplane/oidc` (montada em `/app/oidc-keys:ro`):

   ```sh
   sudo mkdir -p /opt/superplane/oidc
   sudo openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 \
     -out /opt/superplane/oidc/signing-key.pem
   sudo chown -R 65534:65534 /opt/superplane/oidc
   sudo chmod 755 /opt/superplane/oidc
   sudo chmod 600 /opt/superplane/oidc/signing-key.pem
   ```

4. **DNS na Cloudflare:** crie o registro A `superplane.sperium.net` →
   `100.125.232.245` em modo **DNS only** (nuvem cinza, sem proxy público).
5. **Políticas NetBird e firewall:**
   - Clientes autorizados → Asgard `100.125.232.245:443` (HTTPS via Traefik).
   - Asgard → worker escolhido `<WORKER_NETBIRD_IP>:5672` (AMQP).
   - *(Opcional)* Admin → worker `<WORKER_NETBIRD_IP>:15672` (RabbitMQ Management UI).
   - Nenhuma porta (`443`, `5672`, `15672`, `8000`) deve ser exposta na Internet.

## Variáveis e segredos no Komodo

Configure **somente** no ambiente privado das stacks no Komodo (use referências
de segredo `[[...]]` para valores sensíveis; nunca grave valores no Git).

### Stack `rabbitmq` (`composes/utils/rabbitmq.compose.yml`)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `RABBITMQ_NETBIRD_IP` | Sim | IP da interface NetBird do worker (Muspelheim ou Niflheim). |
| `RABBITMQ_DEFAULT_USER` | Sim | Usuário dedicado do RabbitMQ (ex.: `superplane`). |
| `RABBITMQ_DEFAULT_PASS` | Sim | Senha forte gerada (ex.: `openssl rand -hex 16`). |
| `RABBITMQ_DEFAULT_VHOST` | Não | Virtual host (padrão: `/`). |
| `RABBITMQ_VERSION` | Não | Tag da imagem (padrão: `3.8.17-management-alpine`). |

### Stack `superplane` (`composes/home/superplane.compose.yml`)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `SUPERPLANE_VERSION` | Sim | Tag fixada de release (ex.: `v1.2.0`). |
| `DB_USERNAME` | Sim | Role dedicada criada no `postgres-asgard`. |
| `DB_PASSWORD` | Sim | Senha da role no PostgreSQL. |
| `RABBITMQ_URL` | Sim | URL AMQP apontando para o worker (`amqp://<USER>:<PASS>@<WORKER_NETBIRD_IP>:5672`). |
| `BLOB_STORAGE_SIGNING_KEY` | Sim | Gere com `openssl rand -hex 32`. |
| `ENCRYPTION_MASTER_KEYS` | Sim | Formato `env://host-v1:<base64>` (gere a chave com `openssl rand -base64 32`). |
| `JWT_SECRET` | Sim | Gere com `openssl rand -hex 32`. |
| `FLEET_MANAGER_API_TOKEN` | Sim | Gere com `openssl rand -hex 32` (compartilhado entre `app` e `fleet-manager`). |
| `DB_HOST` / `DB_PORT` / `DB_NAME` | Não | Padrões: `postgres`, `5432`, `superplane`. |
| `OIDC_KEYS_HOST_PATH` | Não | Padrão: `/opt/superplane/oidc`. |
| `FLEET_MANAGER_VERSION` / `RUNNER_STABLE_VERSION` | Não | Padrões: `v0.3.0-docker` e `v0.7.1`. |
| `SUPERPLANE_RUNNER_WARM_CAPACITY` / `SUPERPLANE_RUNNER_MAX_CAPACITY` | Não | Padrões: `0` e `2`. |
| `RESEND_API_KEY` / `EMAIL_FROM_ADDRESS` | Não | Opcionais para envio de convites por email. |

*(Lembrete: para o `superplane` em Asgard, evite caracteres especiais sem URL-encoding em `DB_PASSWORD` / senha dentro de `RABBITMQ_URL`, ou codifique-os corretamente na URL AMQP.)*

## Segurança e backup

- **Docker socket no `fleet-manager`:** `fleet-manager` monta
  `/var/run/docker.sock` para criar containers runner locais em Asgard, o que
  equivale a privilégio elevado sobre o daemon Docker do host. Se não precisar
  de runners Docker locais, desative/remova o serviço `fleet-manager` e ajuste
  `START_RUNNER_*` para `"no"`.
- **Persistência e backup:** `blob-data`, `runner-active-logs`,
  `/opt/superplane/oidc`, `rabbitmq-data` e o banco PostgreSQL `superplane`
  ainda **não possuem backup/restauração automatizados**. Mantenha backup
  protegido especialmente da chave OIDC, de `ENCRYPTION_MASTER_KEYS` e do banco
  PostgreSQL (perder a chave mestre impede descriptografar dados existentes).

## Ordem de deploy no Komodo

1. Crie o banco/role `superplane` no `postgres-asgard` e gere a chave OIDC em
   `/opt/superplane/oidc` no host Asgard.
2. Suba a stack Git **`rabbitmq`** (`composes/utils/rabbitmq.compose.yml`) no
   worker escolhido (**Muspelheim** ou **Niflheim**) e confirme o healthcheck.
3. Suba a stack Git **`superplane`** (`composes/home/superplane.compose.yml`)
   em **Asgard** (não cole YAML inline — o bind relativo
   `./superplane.fleet-manager.yaml` exige o checkout Git). O nome da stack no
   Komodo precisa ser **`superplane`** para criar a rede `superplane_default`.
4. Faça **redeploy da stack Git `minio-https`** em **Asgard** (conecta o
   Traefik à rede `superplane_default` com alias `superplane.sperium.net` e
   recarrega `composes/core/minio-https.dynamic.yml`). Veja
   `docs/minio-https.md`.
5. Valide de um cliente NetBird autorizado:
   `curl -v https://superplane.sperium.net/` (certificado válido, sem `-k`).

## Rollback

Se precisar remover o SuperPlane em Asgard:

1. Remova o router e service `superplane-web` de
   `composes/core/minio-https.dynamic.yml` **e** a rede externa `superplane` de
   `composes/core/minio-https.compose.yml` (para não bloquear a recriação do
   proxy por rede ausente).
2. Faça redeploy de `minio-https` via Git no Komodo e remova o registro DNS A
   `superplane.sperium.net`, preservando `minio-s3`, `finance-web` e o volume
   ACME.
3. Pare/remova as stacks `superplane` (Asgard) e `rabbitmq` (worker), mantendo
   os volumes se quiser preservar dados para restauração.
