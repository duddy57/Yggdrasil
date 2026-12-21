# PostgreSQL e MinIO privados em Asgard

Dois projetos Docker Compose **standalone**, independentes, destinados a Asgard
(aarch64). Os arquivos são `composes/core/postgres.compose.yml` e
`composes/core/minio.compose.yml`. Não substituem nem migram automaticamente as
stacks legadas em `composes/utils/`; antes da implantação, confira conflitos de
portas, volumes e clientes e planeje a migração separadamente. Não rode duas
instâncias com o mesmo conjunto de clientes sem esse plano.

## Antes de implantar

- Confira capacidade **disponível**, não só a capacidade total: `free -h`,
  `df -h /` e espaço dos volumes Docker em Asgard. Os tetos provisórios são
  PostgreSQL 0,5 CPU/1 GiB e MinIO 0,5 CPU/512 MiB; estime também crescimento
  de dados, WAL e objetos, além de folga no disco.
- Confirme a existência do IP NetBird em Asgard, a restrição de acesso via
  políticas NetBird/firewall e a ausência de conflito nas portas 5432, 9000 e
  9001. As portas ficam vinculadas **somente** a
  `${ASGARD_NETBIRD_IP}`: PostgreSQL `5432/tcp`, API S3 `9000/tcp` e console
  MinIO `9001/tcp`; não há Traefik público nem rede Docker externa.
- Não há backup/restauração configurados para estes volumes. A escolha do NAS
  ainda está pendente; até definir backup consistente de PostgreSQL e MinIO,
  retenção, cópia externa e **teste de restauração**, a perda do disco/volume
  pode significar perda irreversível de dados. Não considere a persistência
  local um backup.
- A imagem MinIO `pgsty/minio:RELEASE.2026-08-04T00-00-00Z-arm64` é um
  **fork de terceiros aceito explicitamente**, não a imagem oficial: avalie
  proveniência, atualizações e compatibilidade antes de uso em produção. O
  healthcheck usa `mc ready local`, como no Compose legado; confirme que a
  imagem contém `mc` e que o alias `local` funciona após subir.

## Komodo

1. Crie **duas Stacks separadas** no servidor Asgard, cada uma a partir da
   origem Git deste repositório, apontando respectivamente para
   `composes/core/postgres.compose.yml` e `composes/core/minio.compose.yml`.
   Não use modo Swarm nem a rede externa das stacks legadas.
2. Configure apenas no ambiente/segredos das Stacks, nunca no Git:

   | Stack | Variáveis obrigatórias |
   |---|---|
   | PostgreSQL | `ASGARD_NETBIRD_IP`, `POSTGRES_USER`, `POSTGRES_PASSWORD` |
   | MinIO | `ASGARD_NETBIRD_IP`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD` |

   Use credenciais administrativas fortes e distintas. O banco inicial é
   `postgres`; variáveis de inicialização do PostgreSQL/MinIO não redefinem
   usuários ou senhas em volumes já inicializados. Os volumes Compose
   `postgres-data` e `minio-data` persistem localmente, separados por projeto.
3. Depois de verificar portas, volumes e limites com `docker compose -f
   <arquivo> config` (com valores de teste para variáveis obrigatórias), só
   implante com autorização e valide os healthchecks e a restrição das portas.
   Não copie dados antigos sem um procedimento de migração e rollback.

## Clientes futuros

- Para cada aplicação, crie **seu próprio banco e role PostgreSQL** com
  permissões mínimas; não forneça `POSTGRES_USER`/`POSTGRES_PASSWORD` de
  administração aos clientes. Endpoint privado:
  `${ASGARD_NETBIRD_IP}:5432`. Planeje TLS se houver requisito de
  confidencialidade além da malha NetBird.
- Para cada aplicação S3, crie bucket e chave de acesso próprios com política
  restrita ao bucket e operações necessárias; **não** distribua as credenciais
  `MINIO_ROOT_*`. API privada:
  `http://${ASGARD_NETBIRD_IP}:9000`; console administrativo:
  `http://${ASGARD_NETBIRD_IP}:9001`. O HTTP trafega na malha NetBird,
  sem TLS na aplicação; não exponha estas portas publicamente.
- Documente donos, nomes dos bancos/buckets, política de acesso, segredos
  externos, consumo e recuperação quando houver aplicações concretas.
