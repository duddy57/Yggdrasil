# OpenMonetis v2 no Muspelheim

Instalação nova e privada via NetBird. No Komodo, selecione o servidor Muspelheim e configure as variáveis do stack como referências aos segredos do Komodo (não grave valores no Git):

- `DATABASE_URL`: URL PostgreSQL do banco e role **dedicados e vazios** já criados no Asgard (`100.125.232.245:5432`). A senha deve ser codificada para uso em URL quando necessário. O migrator, a API e o worker usam esta mesma variável.
- `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`: credenciais de uma chave com acesso limitado ao bucket do OpenMonetis; criar bucket e chave no MinIO **antes** de iniciar o stack.
- `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT`: bucket, região e URL da API S3 do MinIO (`http://100.125.232.245:9000`, **não** a porta 9001 da console). A API usa as cinco variáveis S3; o web usa bucket, região e endpoint.
- `MUSPELHEIM_NETBIRD_IP`, `APP_PORT`: IP da interface NetBird no Muspelheim e porta do web. O Compose publica **somente** nesse IP; confira que ele está atribuído ao host e que as políticas NetBird autorizam apenas os clientes desejados.
- `OPENMONETIS_VERSION` e demais variáveis da aplicação exigidas pelo Compose: forneça valores compatíveis com a versão de imagem escolhida. A versão ainda não foi definida; confirme a documentação da versão antes do deploy, sobretudo autenticação (não presumir suporte a OIDC genérico).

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
APP_PORT=<porta-privada>
```

Use variáveis secretas do Komodo para `DATABASE_URL` e as duas credenciais S3.
As configurações de autenticação (`BETTER_AUTH_*`, `DEVICE_TOKEN_SECRET`,
origens/URLs) também precisam ser definidas antes do deploy. A documentação
atual do OpenMonetis v2 descreve senha e Google OAuth; não documenta um
provedor OIDC genérico configurável.

Pré-voo: confirme conectividade do Muspelheim ao PostgreSQL em `100.125.232.245:5432` e à API MinIO em `100.125.232.245:9000` via NetBird, permissões da role no banco e da chave no bucket, e acesso dos clientes à porta web pelo IP NetBird. Verifique firewall e binds no Asgard e no Muspelheim. O migrator precisa terminar com sucesso antes da API e do worker; o web aguarda a API saudável. Confira recursos **disponíveis** (CPU/RAM/disco) no Muspelheim e estratégia de backup do banco e bucket antes de implantar; a capacidade livre não foi inventariada.

**Bloqueio para produção:** a API do OpenMonetis 0.24.0 rejeita
`S3_ENDPOINT` em HTTP (`S3_ENDPOINT must use HTTPS in production`).
O MinIO em `100.125.232.245:9000` serve apenas HTTP; use
`https://s3.sperium.net` somente depois de implantar e validar o proxy
privado descrito em `docs/minio-https.md`. Não contorne a validação
mudando `NODE_ENV` e não use a console MinIO (porta 9001) como endpoint S3.
