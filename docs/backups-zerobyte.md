# Backups em Asgard com Zerobyte e R2

Estado em 18/12/2026: servidor Zerobyte implantado em Asgard; as duas Sources
foram criadas. O job manual de dumps concluiu com **Success** (primeiro
snapshot de 1,03 MiB), e o usuário confirmou restauração em destino isolado.
O usuário informou que agendou o job diário com retenção de 30 dias; os
horários efetivos ainda não foram registrados aqui. As chaves `encryption.key`
e `core.key` foram arquivadas em GPG e guardadas fora de Asgard, com senha
separada. O teste de restauração em Mongo isolado **ainda está pendente**. O
trabalho foi pausado para observar armazenamento, operações e cobrança do R2;
Grafana e histórico LGTP ficam para uma próxima fase. A
primeira fase cobre o dump lógico do Komodo Core; não inclui cópia dos volumes ativos
de Mongo, Grafana, Prometheus, Loki ou Tempo. Históricos de métricas, logs e
traces continuam sem backup até uma segunda fase com snapshot ou parada
controlada; Grafana exige cópia consistente da sua base.

## Pré-requisitos e limites

- O destino é Asgard, com Docker standalone e acesso administrativo pela
  NetBird. Confira novamente `free -h`, `df -h /` e `docker volume ls` antes de
  subir a Stack. CPU `1.0` e memória `2G` no Compose são tetos **provisórios**.
- Os volumes efetivos identificados em Asgard são
  `komodo-bootstrap_backups` e `komodo-bootstrap_keys`. Eles são montados no
  Zerobyte em **leitura**, separados, sem acesso ao socket Docker. Se o projeto
  Compose do Core mudar, atualize os nomes externos antes de implantar.
- A role Ansible `zerobyte_agent` existente aponta para outro controlador e
  autoriza `/srv/docker/volumes`, mas o Docker de Asgard usa `/var/lib/docker`.
  **Não execute** esse playbook para esta fase; o servidor Zerobyte usa fontes
  locais, sem agente remoto.
- R2 sozinho não torna a cópia imutável: uma credencial com permissão de
  escrita/remoção pode apagar objetos. Guarde uma cópia independente das
  credenciais e da chave de recuperação; planeje uma segunda cópia depois.

## Gerar uma fonte consistente

Komodo Core 2.3.4 oferece o procedimento `Backup Core Database`, normalmente
agendado diariamente às 01:00. Confira no painel se ele existe e está
habilitado; execute-o manualmente uma vez e confirme que surgiu uma pasta
datada em `/backups` do Core. Esse é um dump lógico do Mongo: **não** selecione
`komodo-bootstrap_mongo-data` nem `komodo-bootstrap_mongo-config` como fontes
do Zerobyte. O Core guarda por padrão os 14 dumps locais mais recentes; isso
não é a retenção remota de 30 dias.

As chaves de `/config/keys` **não** fazem parte do dump. Preserve pelo menos
`encryption.key` e `core.key`: sem a primeira, o Core não consegue abrir os
segredos restaurados; sem a segunda, Periphery rejeita a conexão após restore.
Não imprima nem envie o conteúdo dessas chaves.

## Implantar o servidor privado

Crie uma Stack Komodo em Asgard a partir do Git, arquivo
`composes/core/zerobyte.compose.yml`. Configure as variáveis no ambiente da
Stack, **sem valores no Git**:

| Nome | Uso |
|---|---|
| `ASGARD_NETBIRD_IP` | IP NetBird atual de Asgard (na preparação: `100.125.232.245`). |
| `ZEROBYTE_APP_SECRET` | Valor aleatório estável com pelo menos 32 caracteres, guardado fora do Git. |

O Compose deve publicar somente `4096/tcp` nesse IP, persistir
`/var/lib/zerobyte` e montar as fontes em `/sources/komodo-backups` e
`/sources/komodo-keys` como read-only. Não use Traefik público, Docker socket,
`SYS_ADMIN` ou `/dev/fuse` para estas fontes locais. Restrinja o acesso ao
painel no NetBird a administradores. Se o Komodo estiver indisponível, o mesmo
Compose pode ser iniciado manualmente com variáveis locais e os volumes
Docker já existentes; documente essa operação fora do painel.

## Repositório R2 e agendamento

1. Crie/use um bucket **privado** no R2 e uma credencial S3 `Object Read &
   Write` restrita ao bucket. O endpoint comum é
   `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`; buckets com jurisdição
   usam o endpoint correspondente. Não cole access key, secret key ou senha
   de recuperação neste repositório ou no chat.
2. No Zerobyte, crie um repositório R2 e uma origem do tipo diretório em
   `/sources/komodo-backups`. A origem `/sources/komodo-keys` deve ficar em
   repositório separado **e com segredo independente** ou ser preservada em
   outro cofre/offline. Atenção: dois repositórios **novos na mesma
   organização Zerobyte usam a mesma recovery key**, portanto separá-los
   apenas por nome não protege as chaves de quem obtiver essa senha. Não crie
   job automático para as chaves antes de decidir essa separação. As fontes
   são read-only: restaure somente em `/restores`, nunca sobre o volume ativo.
3. Agende o backup diário **depois** do procedimento do Core (por exemplo
   02:00, horário de São Paulo), um job de cada vez. Configure retenção
   explícita de **30 dias** no Zerobyte e confira como ele aplica a política
   por agendamento. Não use regra R2 de exclusão por idade sobre objetos do
   Restic, pois snapshots podem compartilhar blocos.
4. Baixe e guarde o `restic.pass` da organização **fora de Asgard**, junto das
   instruções de recuperação do endpoint/bucket. Repositórios novos da mesma
   organização compartilham essa senha Restic. Preserve
   também `ZEROBYTE_APP_SECRET` separadamente. O volume de estado do
   Zerobyte não é, por si só, um backup off-site.

## Aceitação

Antes de declarar a proteção pronta, verifique no painel a data e o resultado
dos jobs, restaure um dump e as chaves **separadamente em `/restores`**, e teste
o dump em um Mongo 7 isolado, sem Core/Periphery conectados ao ambiente real.
Comprove também que um `restic` externo consegue ler o repositório no R2 com
a chave de recuperação guardada fora de Asgard. Registre o tempo e a perda
potencial de dados (RTO/RPO). Falhas de dump, envio ou restauração devem gerar
alerta; a existência de um job verde não prova que a recuperação funciona.

Fontes: [backup do Komodo 2.3.4](https://github.com/moghtech/komodo/blob/v2.3.4/docsite/docs/setup/backup.md),
[instalação do Zerobyte](https://zerobyte.app/docs/installation),
[chaves de recuperação](https://zerobyte.app/docs/guides/recovery-key-and-repository-passwords),
[tokens R2](https://developers.cloudflare.com/r2/api/tokens/).
