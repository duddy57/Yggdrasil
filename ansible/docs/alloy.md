# Alloy em cada nó NetBird

O grupo `alloy` inclui Asgard, Muspelheim e Niflheim. O playbook
`playbooks/alloy_config.yml` **não instala nem inicia** o Alloy: cria
`/etc/alloy/conf.d`, `/var/lib/alloy/data` e copia apenas
`observabilidade/alloy/node-base.alloy` para o host. Execute-o somente
depois de promover e validar o acesso privado a cada nó. Ele recusa arquivos
`.alloy` extras no diretório para evitar misturar perfis incompatíveis; revise
qualquer configuração anterior antes de migrar.

O perfil mínimo coleta métricas de host e containers e logs Docker. Não
habilita OTLP, syslog, journal ou scrape do Traefik. Os outros arquivos em
`observabilidade/alloy/` são exemplos/fluxos distintos e não são copiados
pelo playbook. O container é gerido pelo Komodo usando
`composes/utils/alloy.compose.yml`; nenhuma porta é publicada. O socket
Docker é montado para descoberta/coleta: **montá-lo como `:ro` não transforma
a API Docker em somente leitura**, portanto trate o container como componente
privilegiado e não o exponha a usuários não confiáveis.

Antes do deploy no Komodo, configure no ambiente de **cada host**:

- `HOST_NAME`: nome daquele nó.
- `PROMETHEUS_REMOTE_WRITE_URL`: URL privada do Prometheus em Asgard,
  incluindo `/api/v1/write`; confirme que o receiver remote-write está ativo.
- `LOKI_PUSH_URL`: URL privada do Loki em Asgard, incluindo
  `/loki/api/v1/push`.
- `ALLOY_MEMORY_LIMIT` e `ALLOY_CPU_LIMIT`: limites por nó conforme
  recursos **disponíveis**. O padrão do Compose é apenas provisório;
  Muspelheim e Niflheim têm 1 GB de RAM total, não 1 GB livre.

Não derive o endereço NetBird de Asgard do output Terraform (ele fornece
apenas IP público). Confirme a conectividade privada e as ACLs NetBird
dos três nós até Prometheus e Loki antes de subir os containers.
`/var/lib/alloy/data` guarda estado/WAL: preserve-o em atualização; inclua
na política de backup se precisar recuperar posição/filas sem ressincronização.
Não são necessários segredos no Git.

Valide o Compose antes do deploy com valores de teste para as variáveis:

```bash
HOST_NAME=asgard \
PROMETHEUS_REMOTE_WRITE_URL=http://127.0.0.1:9090/api/v1/write \
LOKI_PUSH_URL=http://127.0.0.1:3100/loki/api/v1/push \
docker compose -f composes/utils/alloy.compose.yml config
```

Os endereços `127.0.0.1` acima servem **somente para validar o Compose**;
dentro do container não apontam para os serviços de Asgard. Confira portas
(nenhuma publicada), mounts e limites no resultado. A sintaxe do arquivo
`.alloy` requer validação separada com a CLI do Alloy; `docker compose config`
não valida pipelines. Não execute `docker compose up` nem faça deploy pelo
Komodo antes de validar configuração, capacidade e destinos reais.
