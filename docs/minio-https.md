# HTTPS privado para a API MinIO em Asgard

`composes/core/minio-https.compose.yml` é uma stack Komodo **separada** da
stack MinIO existente. Usa Traefik v3.7.17 com provedor de arquivo (sem socket
Docker, provedor Docker, dashboard ou regra curinga), roteando
`https://s3.sperium.net` para `http://minio:9000` na rede Docker externa
`minio_default`, `https://finance.sperium.net` para `http://finance-web:7002`
na rede Docker externa `finance_default` (OpenMonetis no próprio Asgard),
`https://superplane.sperium.net` para `http://superplane-app:8000` na rede
Docker externa `superplane_default` (SuperPlane no próprio Asgard),
`https://grafana.sperium.net` para `http://grafana:3000` na rede Docker
externa `observabilidade_monitoring` (Grafana no próprio Asgard) e
`https://pocketid.sperium.net` para `http://100.125.60.154:1411` (Pocket ID
v3 no Muspelheim via NetBird).
Publica somente `100.125.232.245:443` (NetBird); a porta
443 pública **não** deve ser aberta. A console MinIO na porta 9001 não passa
por este proxy; não altere a stack MinIO por causa deste procedimento.

## Pré-requisitos e decisões pendentes

- Confirme no host Asgard o IP NetBird `100.125.232.245`, 443 livre nesse IP,
  a rede Docker `minio_default` e o container MinIO conectado a ela com alias
  DNS `minio`, respondendo na API HTTP 9000. Se a rede/alias não existir,
  **não implante** este proxy: planeje a conexão sem mexer na stack em execução
  inadvertidamente. A porta 9000 já publicada pela stack MinIO continua como
  está; restrinja-a via NetBird/firewall.
- Revise firewall e políticas NetBird: autorize 443/tcp somente aos peers
  necessários, sem encaminhamento de porta no roteador, regra de firewall
  pública ou bind `0.0.0.0`. Confirme também que 9000/9001 não ficaram públicos.
- Meça CPU, RAM e disco **disponíveis** em Asgard e uso atual antes de implantar.
  O limite proposto para o proxy é 0,5 CPU/512 MiB e os logs giram em
  3 × 20 MiB; o volume local `minio-https_acme-data` guarda certificados e
  cresce pouco. Esta alocação é **provisória** sem inventário de uso real.
- DNS: crie em Cloudflare um registro A `s3.sperium.net` →
  `100.125.232.245`, em modo **DNS only** (nuvem cinza, sem proxy). O IP
  NetBird não é publicamente roteável: clientes fora da malha não poderão
  alcançá-lo, mesmo que o nome seja público. Alternativamente, use DNS privado
  para os peers NetBird. A emissão ACME DNS-01 verifica somente o TXT no DNS
  público via Cloudflare; não requer A público nem 80/443 abertos na Internet.
- Para a rota web, crie também A `finance.sperium.net` →
  `100.125.232.245` em **DNS only** (ou DNS privado equivalente). Permita
  clientes autorizados → Asgard `100.125.232.245:443` pelas políticas NetBird
  e firewall; não publique `443` nem `7002` na Internet e não abra portas
  públicas adicionais. Como o `finance` roda no próprio Asgard, a stack
  `finance` (`composes/home/finance.compose.yml`) precisa estar implantada
  **antes** do redeploy de `minio-https` para criar a rede externa
  `finance_default` com o alias `finance-web`. Na rede `finance_default`, o
  Traefik declara os aliases `s3.sperium.net` e `finance.sperium.net` para que
  `api`/`web` do `finance` cheguem ao proxy via Docker local, sem hairpin pelo
  IP NetBird do host.
- Para a rota do SuperPlane, crie A `superplane.sperium.net` →
  `100.125.232.245` em **DNS only** (ou DNS privado equivalente). Suba a stack
  `superplane` (`composes/home/superplane.compose.yml`) em Asgard **antes** do
  redeploy de `minio-https` para criar a rede externa `superplane_default` com
  o alias `superplane-app`. Na rede `superplane_default`, o Traefik declara o
  alias `superplane.sperium.net`. Veja `docs/superplane.md`.
- Para a rota do Grafana, crie A `grafana.sperium.net` → `100.125.232.245`
  em **DNS only** (ou DNS privado equivalente). Suba a stack `observabilidade`
  (`composes/utils/lgtp.compose.yml`) em Asgard **antes** do redeploy de
  `minio-https` para garantir a rede externa `observabilidade_monitoring`. O
  Traefik declara os aliases `grafana.sperium.net` e `pocketid.sperium.net`
  nessa rede para evitar hairpin (ex.: futuro OIDC com Pocket ID). A porta
  `3000` não é mais publicada no host. Veja `ansible/docs/servicos-centrais.md`.
- Para a rota do Pocket ID, crie A `pocketid.sperium.net` →
  `100.125.232.245` em **DNS only** (ou DNS privado equivalente). O Pocket ID
  v3 roda no **Muspelheim** com SQLite (`composes/core/pocketid.compose.yml`):
  libere **Asgard (contêiner Traefik) → Muspelheim `100.125.60.154:1411`** nas
  políticas NetBird e firewall (não há rede externa do Pocket ID em Asgard).
  O Traefik mantém o alias `pocketid.sperium.net` em `finance_default` e
  `superplane_default` para evitar hairpin em chamadas OIDC server-to-server
  dentro de Asgard. Veja `docs/pocketid.md`.
- Para o scrape de métricas do Traefik pelo Alloy em Asgard, `minio-https`
  habilita `--entrypoints.metrics.address=:8082` e `--metrics.prometheus=true`
  (sem publicar a porta `8082` no host) e conecta à rede externa
  `alloy-asgard_default` com alias `traefik`. Suba a stack `alloy` em Asgard
  antes do redeploy de `minio-https` se `alloy-asgard_default` ainda não
  existir. Veja `ansible/docs/alloy.md`.
- Crie token Cloudflare de escopo mínimo para a zona `sperium.net`: permissões
  **Zone:DNS:Edit** e **Zone:Zone:Read**, restritas à zona. Guarde o token
  somente como segredo Komodo, nunca no Git, logs ou comando compartilhado.
  O email ACME também deve ser definido no ambiente da stack.

## Stack Komodo

1. Crie uma stack Git standalone no servidor **Asgard**, com Compose path
   `composes/core/minio-https.compose.yml` e arquivo auxiliar
   `composes/core/minio-https.dynamic.yml` presente no **mesmo checkout Git**.
   Não cole apenas o YAML do Compose em modo inline: o bind relativo
   `./minio-https.dynamic.yml` é resolvido em relação à pasta do Compose
   (`composes/core/`) no diretório de execução Git do Komodo. Confira o caminho
   do bind gerado antes de iniciar a stack.
2. Configure `ASGARD_NETBIRD_IP=100.125.232.245`, `ACME_EMAIL` e
   `CF_DNS_API_TOKEN` na configuração privada da stack. Para o token, use
   referência a segredo Komodo `[[...]]` no campo de ambiente apropriado,
   não o valor em texto no repositório. Verifique como a sua instalação do
   Komodo resolve referências `[[...]]` no ambiente da stack. Não imprima o
   Compose renderizado com o token real: `docker compose config` inclui
   variáveis de ambiente resolvidas.
3. O volume Compose `minio-https_acme-data` persiste `/acme/acme.json`.
   Inclua-o em backup protegido com permissões restritas: contém a chave ACME
   e certificados. Garanta que Traefik consiga gravá-lo; o arquivo ACME deve
   ter permissões `0600`. Backup e restauração dos **dados MinIO** seguem
   pendentes (veja `docs/postgres-minio.md`); este proxy não os protege.

## Verificação e operação

Antes de implantar, valide com **valores fictícios** e confira bind, rede,
volume e limites sem imprimir segredo:

```sh
ASGARD_NETBIRD_IP=100.125.232.245 ACME_EMAIL=test@example.invalid \
  CF_DNS_API_TOKEN=dummy docker compose \
  -f composes/core/minio-https.compose.yml config --format json |
  jq '{ports: .services.traefik.ports, networks: .networks,
       volumes: .services.traefik.volumes,
       cpus: .services.traefik.cpus,
       mem_limit: .services.traefik.mem_limit}'
```

Após autorização para deploy, confirme o certificado público confiável com
cliente conectado à NetBird (`curl -v https://s3.sperium.net/minio/health/live`
ou `openssl s_client -connect 100.125.232.245:443 -servername s3.sperium.net`).
Use CA pública normal, não `-k`; emissão pode aguardar propagação DNS. Confira
que o endpoint correto é API S3, não a console, e que peers não autorizados e
acesso fora da NetBird não chegam à porta. Monitore erros ACME e prazo de
validade: Traefik renova automaticamente via DNS-01 enquanto o token estiver
válido e o volume ACME gravável. Evite recriar/remover o volume para não perder
estado nem provocar limites de emissão.

Para a rota web, após publicar o arquivo auxiliar no checkout Git da stack
`minio-https`, faça **redeploy da stack Git `minio-https` no Komodo**, não
da stack `finance` pelo agente. Confirme que o arquivo montado foi atualizado
e que o Traefik recarregou a configuração. De um cliente NetBird autorizado,
teste `curl -v https://finance.sperium.net/` (sem `-k`) e valide o certificado
para `finance.sperium.net`, a UI/login e a rota S3 existente. DNS-01 emite
certificado para o novo host sem exigir 443 público. Veja `docs/finance.md`
para as URLs de autenticação e para verificar os recursos servidos via HTTPS.

Rollback **apenas da rota web**: remova o router e service `finance-web` do
arquivo dinâmico e, caso a stack `finance` (rede `finance_default`) também
seja removida, remova a rede externa `finance` de
`composes/core/minio-https.compose.yml` para não impedir a recriação do proxy.
Em seguida, faça redeploy de `minio-https` via Git no Komodo e remova o
registro A `finance.sperium.net`; preserve `minio-s3`, o registro
`s3.sperium.net`, a stack e o volume ACME para não interromper o S3.

Rollback **apenas da rota `superplane-web`**: remova o router e service
`superplane-web` do arquivo dinâmico e, caso a stack `superplane` (rede
`superplane_default`) também seja removida, remova a rede externa `superplane`
de `composes/core/minio-https.compose.yml` para não impedir a recriação do
proxy. Em seguida, faça redeploy de `minio-https` via Git no Komodo e remova o
registro A `superplane.sperium.net`.

Rollback **apenas da rota `pocketid-web`**: remova o router e service
`pocketid-web` do arquivo dinâmico e os aliases `pocketid.sperium.net` de
`composes/core/minio-https.compose.yml`. Em seguida, faça redeploy de
`minio-https` via Git no Komodo e remova o registro A `pocketid.sperium.net`.

Rollback **apenas da rota `grafana`**: remova o router e service `grafana`
do arquivo dinâmico e, caso a stack `observabilidade` (rede
`observabilidade_monitoring`) também seja removida, remova a rede externa
`observabilidade` de `composes/core/minio-https.compose.yml` para não impedir
a recriação do proxy. Em seguida, faça redeploy de `minio-https` via Git no
Komodo e remova o registro A `grafana.sperium.net`.

Rollback **apenas da coleta de métricas do Traefik**: remova as flags
`--entrypoints.metrics.*` e `--metrics.prometheus.*` e a rede externa `alloy`
de `composes/core/minio-https.compose.yml` (e `metrics-traefik.alloy` em
`ansible/inventory/host_vars/asgard.yml`), depois faça redeploy de
`minio-https`.

Rollback **do proxy inteiro** (também interrompe a API S3): pare/remova
**somente** a stack `minio-https` no Komodo, sem remover
o volume `minio-https_acme-data` ou a stack/volume MinIO. Clientes que
permitem HTTP podem usar temporariamente `http://100.125.232.245:9000` na
NetBird se a política permitir; **OpenMonetis 0.24.0 não aceita esse
fallback em produção** e ficará indisponível para anexos até o HTTPS voltar.
A recuperação do volume ACME exige backup testado.
