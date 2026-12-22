# OpenMonetis v2 no Muspelheim

Instalação nova e privada via NetBird. A UI passa a ser acessada por
`https://finance.sperium.net` (Traefik em Asgard → web HTTP em Muspelheim),
em vez de `http://100.125.60.154:7002`. No Komodo, selecione o servidor
Muspelheim e configure as variáveis do stack como referências aos segredos do
Komodo (não grave valores no Git):

- `DATABASE_URL`: URL PostgreSQL do banco e role **dedicados e vazios** já criados no Asgard (`100.125.232.245:5432`). A senha deve ser codificada para uso em URL quando necessário. O migrator, a API e o worker usam esta mesma variável.
- `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`: credenciais de uma chave com acesso limitado ao bucket do OpenMonetis; criar bucket e chave no MinIO **antes** de iniciar o stack.
- `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT`: bucket, região e URL HTTPS da API S3 do MinIO (`https://s3.sperium.net`, **não** a porta 9001 da console). A API usa as cinco variáveis S3; o web usa bucket, região e endpoint.
- `MUSPELHEIM_NETBIRD_IP`, `APP_PORT`: IP da interface NetBird no Muspelheim e porta do web (`100.125.60.154:7002` no caminho atual). O Compose publica **somente** nesse IP; confira que ele está atribuído ao host e que as políticas NetBird autorizam apenas Asgard e clientes explicitamente necessários.
- `OPENMONETIS_VERSION` e demais variáveis da aplicação exigidas pelo Compose: forneça valores compatíveis com a versão de imagem escolhida (atualmente `0.24.0`); confirme a documentação da versão antes do deploy, sobretudo autenticação (não presumir suporte a OIDC genérico).

Exemplo de ambiente da Stack no Komodo (substitua a tag, o IP do Muspelheim
e os nomes das variáveis secretas conforme sua configuração; não cole senhas
nem URLs com senha aqui ou no Git):

```dotenv
OPENMONETIS_VERSION=<tag-fixada>
DATABASE_URL=[[OPENMONETIS_DATABASE_URL]]
S3_ACCESS_KEY_ID=[[OPENMONETIS_S3_ACCESS_KEY_ID]]
S3_SECRET_ACCESS_KEY=[[OPENMONETIS_S3_SECRET_ACCESS_KEY]]
S3_BUCKET=finance
S3_REGION=us-east-1
S3_ENDPOINT=https://s3.sperium.net
MUSPELHEIM_NETBIRD_IP=<ip-netbird-do-muspelheim>
APP_PORT=7002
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

Pré-voo: confirme conectividade do Muspelheim ao PostgreSQL em `100.125.232.245:5432` e à API MinIO via `https://s3.sperium.net` na NetBird, permissões da role no banco e da chave no bucket, e acesso dos clientes ao HTTPS em Asgard. Verifique firewall e binds no Asgard e no Muspelheim. O migrator precisa terminar com sucesso antes da API e do worker; o web aguarda a API saudável. Confira recursos **disponíveis** (CPU/RAM/disco) no Muspelheim e estratégia de backup do banco e bucket antes de implantar; a capacidade livre não foi inventariada.

Para a UI HTTPS, configure A `finance.sperium.net` →
`100.125.232.245` em Cloudflare **DNS only**, sem proxy público. Clientes
NetBird autorizados alcançam Asgard em 443; Traefik em Asgard alcança o
web Muspelheim em `100.125.60.154:7002` via NetBird. Restrinja esse
fluxo no firewall e nas políticas da malha; não exponha 443/7002 ao público.
O proxy Traefik é da stack Git **`minio-https`**: seu redeploy no Komodo
é separado da stack `finance` e deve ser feito pelo operador, não pelo agente.
Veja `docs/minio-https.md`. Verifique a UI com
`curl -v https://finance.sperium.net/` de um cliente NetBird autorizado,
certificado válido (nunca `-k`), login e S3. Se o navegador avisar sobre
`upgrade-insecure-requests` na CSP ao acessar o IP HTTP, a causa é a UI
servida em HTTP com recursos requisitados/convertidos para HTTPS: use o
domínio HTTPS canônico, não desabilite CSP nem tente `https://100.125.60.154:7002`
(o upstream é HTTP). No rollback, remova somente a rota `finance-web` e o
DNS `finance.sperium.net`, mantendo a rota S3 e o volume ACME.

**Bloqueio para produção:** a API do OpenMonetis 0.24.0 rejeita
`S3_ENDPOINT` em HTTP (`S3_ENDPOINT must use HTTPS in production`).
O MinIO em `100.125.232.245:9000` serve apenas HTTP; use
`https://s3.sperium.net` somente depois de implantar e validar o proxy
privado descrito em `docs/minio-https.md`. Não contorne a validação
mudando `NODE_ENV` e não use a console MinIO (porta 9001) como endpoint S3.
