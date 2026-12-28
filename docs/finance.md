# OpenMonetis v2 no Asgard

Instalação privada via NetBird atrás do Traefik (`minio-https`) no **Asgard**.
A UI é acessada por `https://finance.sperium.net` (Traefik em Asgard → alias
`finance-web:7002` na rede Docker interna `finance_default`), sem publicar a
porta `7002` no host. No Komodo, selecione o servidor **Asgard** e configure as
variáveis do stack como referências aos segredos do Komodo (não grave valores
no Git):

- `DATABASE_URL`: URL PostgreSQL do banco e role **dedicados e vazios** já criados no Asgard, usando o host interno `postgres:5432` pela rede Docker externa `postgres-asgard_default` (em vez de `100.125.232.245:5432`). A senha deve ser codificada para uso em URL quando necessário. O migrator, a API e o worker usam esta mesma variável; o serviço `web` não entra na rede `postgres-asgard_default`.
- `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`: credenciais de uma chave com acesso limitado ao bucket do OpenMonetis; criar bucket e chave no MinIO **antes** de iniciar o stack.
- `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT`: bucket, região e URL HTTPS da API S3 do MinIO (`https://s3.sperium.net`, **não** a porta 9001 da console). A API usa as cinco variáveis S3; o web usa bucket, região e endpoint. Na rede `finance_default`, o Traefik publica os aliases `s3.sperium.net` e `finance.sperium.net` para que `api`/`web` cheguem ao proxy pela rede Docker local, evitando hairpin pelo IP NetBird do próprio host (`100.125.232.245:443`).
- `OPENMONETIS_VERSION` e demais variáveis da aplicação exigidas pelo Compose: forneça valores compatíveis com a versão de imagem escolhida (atualmente `0.24.0`); confirme a documentação da versão antes do deploy, sobretudo autenticação (não presumir suporte a OIDC genérico).

Exemplo de ambiente da Stack no Komodo (substitua a tag e os nomes das
variáveis secretas conforme sua configuração; não cole senhas nem URLs com
senha aqui ou no Git):

```dotenv
OPENMONETIS_VERSION=<tag-fixada>
DATABASE_URL=[[OPENMONETIS_DATABASE_URL]]
S3_ACCESS_KEY_ID=[[OPENMONETIS_S3_ACCESS_KEY_ID]]
S3_SECRET_ACCESS_KEY=[[OPENMONETIS_S3_SECRET_ACCESS_KEY]]
S3_BUCKET=finance
S3_REGION=us-east-1
S3_ENDPOINT=https://s3.sperium.net
# URLs públicas/canônicas (não use HTTP ou IP NetBird como origem da UI):
WEB_URL=https://finance.sperium.net
BETTER_AUTH_URL=https://finance.sperium.net
CORS_ORIGIN=https://finance.sperium.net
BETTER_AUTH_TRUSTED_ORIGINS=https://finance.sperium.net
```

Use variáveis secretas do Komodo para `DATABASE_URL` e as duas credenciais S3.
As configurações de autenticação (`BETTER_AUTH_*`, `DEVICE_TOKEN_SECRET`,
origens/URLs) também precisam ser definidas antes do deploy. A documentação
atual do OpenMonetis v2 descreve senha e Google OAuth; não documenta um
provedor OIDC genérico configurável.

Ao mudar a origem da UI para HTTPS, alinhe `WEB_URL`, `BETTER_AUTH_URL` e
`CORS_ORIGIN` à origem canônica acima (sem caminho nem barra final). Use
`BETTER_AUTH_TRUSTED_ORIGINS` somente para origens adicionais necessárias:
na versão v2 documentada, pode ficar vazio se `BETTER_AUTH_URL` já for a
origem canônica; se definido, use `https://finance.sperium.net` e separe
  múltiplas origens confiáveis por vírgula. `OPENMONETIS_URL`, quando usado
pelos scripts de instalação upstream, também deve ser essa origem; o Compose
deste repositório não o repassa. Confira as variáveis e formato da **tag
fixada** antes de aplicar em produção (referência:
https://github.com/felipegcoutinho/openmonetis-v2/blob/main/docs/environment-variables.md).
Mantenha segredos (`BETTER_AUTH_SECRET`, `DEVICE_TOKEN_SECRET` e credenciais)
somente no ambiente privado Komodo. Se houver OAuth, atualize também as URLs
de callback no provedor para a origem HTTPS.
Para anexos, configure separadamente o CORS do bucket MinIO para a origem
`https://finance.sperium.net` e o método `PUT`; `CORS_ORIGIN` da API não
configura o storage.

Pré-voo e recursos (decisão provisória):

- **Arquitetura ARM64 (`aarch64`):** confirme que as imagens
  `ghcr.io/felipegcoutinho/openmonetis-{migrator,api,web}` na tag fixada
  (`0.24.0`) possuem manifestos `linux/arm64` antes de iniciar o deploy em
  Asgard.
- **Capacidade disponível:** meça `free -h`, `df -h /` e espaço dos volumes
  Docker em Asgard antes de implantar (não use apenas a capacidade total do
  `README.md`). Os tetos provisórios no Compose são `api` 1,0 CPU/1 GiB,
  `web` 0,5 CPU/512 MiB, `recurring-worker` 0,5 CPU/512 MiB e `migrator`
  0,5 CPU/512 MiB, com logs `json-file` rotacionados em 3 × 20 MiB. Sem
  inventário de uso real, essa alocação permanece **provisória**.
- **Dependências e redes:** o Komodo usa o nome da stack (`postgres-asgard`,
  `finance`) como prefixo da rede (`<stack>_default`), sobrescrevendo o `name:`
  do Compose. Confirme que as redes Docker `postgres-asgard_default` e
  `minio_default` existem em Asgard, que a role/banco no PostgreSQL e a
  chave/bucket no MinIO estão configurados e que o CORS do bucket permite
  `https://finance.sperium.net` com método `PUT`.
- **Backup:** backup e restauração consistentes do PostgreSQL e do MinIO em
  Asgard continuam pendentes (veja `docs/postgres-minio.md`).

Ordem de migração/implantação no Komodo:

1. **Pare/remova primeiro a stack `finance` no Muspelheim** para evitar dois
   `recurring-worker` atuando simultaneamente sobre o mesmo banco.
2. Em Asgard, configure a stack `finance` apontando para
   `composes/home/finance.compose.yml`: remova `MUSPELHEIM_NETBIRD_IP` e
   `APP_PORT`, e atualize o host do segredo `DATABASE_URL` de
   `100.125.232.245:5432` para `postgres:5432`.
3. **Suba a stack `finance` em Asgard** (isso cria a rede `finance_default`
   com o alias `finance-web`; o migrator precisa concluir antes da API e do
   worker, e o web aguarda a API saudável).
4. **Faça redeploy da stack Git `minio-https` em Asgard** (separada da stack
   `finance`, feita pelo operador): conecta o Traefik à rede `finance_default`
   com os aliases `s3.sperium.net` e `finance.sperium.net` e recarrega
   `composes/core/minio-https.dynamic.yml`. Veja `docs/minio-https.md`.
5. Valide acesso privado via NetBird: `curl -v https://finance.sperium.net/`
   (certificado válido, sem `-k`), login, upload/download de anexos no S3 e
   `curl -v https://s3.sperium.net/minio/health/live`. Após validar, a regra
   antiga da política NetBird Asgard → Muspelheim `7002` pode ser removida.

Para a UI HTTPS, o registro A `finance.sperium.net` → `100.125.232.245`
continua em Cloudflare **DNS only**, sem proxy público. Clientes NetBird
autorizados alcançam Asgard em `443`; não exponha `443` nem `7002` ao público.
A porta `7002` não é mais publicada no host.

Rollback: se precisar desativar/remover o `finance` definitivamente em Asgard,
remova o router/service `finance-web` de `composes/core/minio-https.dynamic.yml`
**e** a rede externa `finance` de `composes/core/minio-https.compose.yml`
(para não bloquear a recriação do proxy por rede ausente), faça redeploy de
`minio-https` e remova o DNS `finance.sperium.net`, preservando `minio-s3` e o
volume ACME. Se o navegador avisar sobre `upgrade-insecure-requests` na CSP ao
acessar via IP HTTP, use o domínio HTTPS canônico e não desabilite a CSP.

**Bloqueio para produção:** a API do OpenMonetis 0.24.0 rejeita
`S3_ENDPOINT` em HTTP (`S3_ENDPOINT must use HTTPS in production`).
O MinIO em `100.125.232.245:9000` serve apenas HTTP; use
`https://s3.sperium.net` somente depois de implantar e validar o proxy
privado descrito em `docs/minio-https.md`. Não contorne a validação
mudando `NODE_ENV` e não use a console MinIO (porta 9001) como endpoint S3.
