# Pocket ID v3 no Muspelheim (SQLite)

Instalação nova e privada via NetBird no worker **Muspelheim**
(`100.125.60.154`, 1 vCPU / 1 GiB RAM) atrás do Traefik (`minio-https`) em
**Asgard**.

- **Acesso:** `https://pocketid.sperium.net` (Traefik em Asgard →
  `http://100.125.60.154:1411` no Muspelheim via NetBird).
- **Banco de dados:** **SQLite** embarcado (padrão da v3, dentro de
  `/app/data`), sem dependência do PostgreSQL global em Asgard.
- **Persistência:** volumes Docker nomeados `pocket-id-data` (`/app/data`) e
  `pocket-id-cache` (`/app/cache`, novo na v3).
- **Exposição:** porta `1411` publicada **somente** no IP NetBird do
  Muspelheim (`POCKET_ID_NETBIRD_IP`).

## Mudanças importantes da v3

- **SQLite por diretório:** omitir `DB_CONNECTION_STRING` usa o SQLite padrão
  dentro de `/app/data`. Na v3, nunca aponte `DB_CONNECTION_STRING` para um
  arquivo `.db` diretamente.
- **`DB_PROVIDER` foi removido:** não é mais necessário (nem usado).
- **Volume de cache obrigatório:** `/app/cache` precisa de volume persistente
  próprio (`pocket-id-cache`).
- **Imagem distroless padrão:** o sufixo `-distroless` não é mais necessário
  na tag `v3` (`ghcr.io/pocket-id/pocket-id:v3`).

## Recursos e capacidade (decisão provisória)

> [!WARNING]
> **Worker de 1 GiB:** Muspelheim tem apenas 1 GiB de RAM total, compartilhado
> com SO, NetBird, Periphery, Alloy e eventual RabbitMQ. Meça `free -h` e
> `df -h /` antes de implantar.

Os limites definidos no Compose são `cpus: 0.5`, `mem_limit: 256m` e logs
`json-file` rotacionados em `3 × 20m`. Sem inventário de uso real do host, essa
alocação permanece **provisória**.

## Pré-requisitos

1. **DNS na Cloudflare:** crie o registro A `pocketid.sperium.net` →
   `100.125.232.245` em modo **DNS only** (nuvem cinza, sem proxy público).
2. **Políticas NetBird e firewall:**
   - Clientes autorizados → Asgard `100.125.232.245:443` (HTTPS via Traefik).
   - **Asgard (contêiner Traefik) → Muspelheim `100.125.60.154:1411`.**
   - Nenhuma porta (`443`, `1411`) deve ser exposta na Internet.
3. **Aliases internos no Traefik:** em Asgard, `minio-https` mantém o alias
   `pocketid.sperium.net` nas redes `finance_default` e `superplane_default`
   para que chamadas OIDC server-to-server entre apps em Asgard evitem hairpin
   pelo IP NetBird do host.

## Variáveis e segredos no Komodo

Configure **somente** no ambiente privado da stack **`pocketid`** no servidor
**Muspelheim** (use referências `[[...]]` para segredos; nunca grave valores
no Git):

| Variável | Obrigatória | Descrição |
|---|---|---|
| `POCKET_ID_NETBIRD_IP` | Sim | IP da interface NetBird do Muspelheim (`100.125.60.154`). |
| `ENCRYPTION_KEY` | Sim | Chave de 32 bytes (gere com `openssl rand -base64 32`). Guarde em backup seguro: perdê-la compromete segredos/credenciais salvos no banco. |
| `APP_URL` | Não | Padrão: `https://pocketid.sperium.net`. |
| `TRUST_PROXY` | Não | Padrão: `true` (para confiar nos cabeçalhos do Traefik). |
| `POCKET_ID_VERSION` | Não | Padrão: `v3`. |
| `TZ` | Não | Padrão: `America/Sao_Paulo`. |
| `MAXMIND_LICENSE_KEY` | Não | Opcional para geolocalização de logins. |

## Persistência e backup

- Com SQLite, **todo o banco vive dentro do volume `pocket-id-data`**
  (`/app/data`). Backup e restauração consistentes de `pocket-id-data` e da
  `ENCRYPTION_KEY` ainda estão pendentes (planeje antes de depender de dados
  críticos). `pocket-id-cache` contém apenas cache.

## Ordem de deploy no Komodo

1. Crie a stack Git **`pocketid`** no servidor **Muspelheim** apontando para
   `composes/core/pocketid.compose.yml` com `POCKET_ID_NETBIRD_IP` e
   `ENCRYPTION_KEY`, e suba a stack.
2. Confirme que o container está `healthy` e que o Asgard alcança
   `http://100.125.60.154:1411` pela NetBird.
3. Faça **redeploy da stack Git `minio-https`** em **Asgard** (recarrega
   `composes/core/minio-https.dynamic.yml` e mantém os aliases
   `pocketid.sperium.net`). Veja `docs/minio-https.md`.
4. De um cliente NetBird autorizado, valide `curl -v https://pocketid.sperium.net/`
   (certificado válido, sem `-k`) e acesse
   **`https://pocketid.sperium.net/setup`** para criar a conta admin inicial
   com Passkey.

## Rollback

Se precisar remover o Pocket ID:

1. Remova o router e service `pocketid-web` de
   `composes/core/minio-https.dynamic.yml`.
2. Remova os aliases `pocketid.sperium.net` de
   `composes/core/minio-https.compose.yml`.
3. Faça redeploy de `minio-https` via Git no Komodo e remova o registro DNS A
   `pocketid.sperium.net`, preservando `minio-s3`, `finance-web`,
   `superplane-web` e o volume ACME.
4. Pare/remova a stack `pocketid` no Muspelheim (preserve `pocket-id-data`
   caso queira restaurar depois).
