# Serviços centrais em Asgard (implantação ainda pendente)

Os três nós usam Docker standalone. O Komodo Core e a stack de observabilidade
foram preparados para acesso inicial **somente pelo IP NetBird de Asgard**.
Nenhum Compose foi executado. Os endereços públicos, DNS externo, Traefik
e o firewall não são configurados por este guia.

## Pré-requisitos

1. Confira `free -h`, `df -h /` e o IP da interface NetBird em Asgard.
   O README informa capacidade **total**, não RAM/disco livres. Reserve espaço
   para Mongo, Prometheus, Loki, Tempo, Grafana e seus volumes.
2. Confirme que a ACL NetBird permite apenas os peers/usuários necessários
   chegarem às portas privadas: Komodo `9120`, HTTPS privado `443` (Grafana via
   `https://grafana.sperium.net`), Prometheus `9090` e Loki `3100`. Grafana
   (`3000`), Mongo e Tempo não publicam portas no host.
3. Os diretórios/arquivos e volumes persistentes devem estar em Asgard.
   Compose cria volumes nomeados para Mongo, chaves/backup Komodo e dados
   LGTP. **Volumes Docker não são backup R2**: planeje exportação, retenção
   e restauração antes de confiar dados neles.
4. Mantenha segredos em arquivos `0600` fora do Git. `.gitignore` ignora
   `compose.env` e `lgtp.env`; não cole senhas ou tokens em comandos,
   screenshots, issue ou chat.

## Komodo Core

`composes/core/komodo.compose.yml` usa Mongo e Core numa rede privada,
com saída do Core numa segunda rede Docker. Só publica `9120` no
`ASGARD_NETBIRD_IP`. O Core **não** depende do Traefik/Swarm legado.
Preencha em Asgard `composes/core/compose.env` a partir de
`komodo.env.example`: IP NetBird, usuário/senha Mongo, admin inicial,
segredos JWT/webhook, `KOMODO_HOST` privado e autenticação local.
`KOMODO_DATABASE_USERNAME`/`PASSWORD` são compartilhados pelo Mongo e Core.
Não use os placeholders literalmente. O arquivo é lido também via
`--env-file` para interpolação do Compose.

Antes de qualquer deploy, valide com o arquivo real (não compartilhe a
saída completa, pois ela pode conter segredos):

```bash
docker compose --env-file composes/core/compose.env \
  -f composes/core/komodo.compose.yml config --quiet
```

Verifique o bind no IP NetBird, os volumes e a ausência de porta Mongo.
Somente depois de confirmar persistência e acesso privado faça o deploy
manual autorizado. A instalação do Periphery via
`ansible/playbooks/periphery.yml` vem **após** Core acessível pelo NetBird;
crie a chave de onboarding no Komodo e guarde-a em Vault local. O Periphery
é serviço systemd nos três nós, não container deste Compose.

## Prometheus, Loki, Tempo e Grafana

`composes/utils/lgtp.compose.yml` é standalone e monta os arquivos
gerenciados pelo Ansible em `/srv/docker/config/observabilidade/` (por padrão;
customizável via `OBSERVABILIDADE_CONFIG_DIR`) por bind read-only. Execute
`uv run ansible-playbook playbooks/observabilidade_config.yml` em `ansible/`
(grupo `observabilidade`, apenas `asgard`) para copiar os arquivos de
`observabilidade/` (`prometheus/prometheus.yaml`, `loki/loki-config.yaml`,
`tempo/tempo.yaml` e `grafana/datasources.yml` → `provisioning/datasources/`)
antes de subir ou recarregar a stack. O Compose recusa criar arquivos de
configuração ausentes como diretórios. A retenção do Prometheus é configurada
pela flag `--storage.tsdb.retention.time=${PROMETHEUS_RETENTION_TIME:-7d}`
(nunca dentro de `prometheus.yaml`). Os dados usam volumes nomeados. Um serviço
`init-volumes` ajusta permissões dos volumes no primeiro uso; revise
proprietários se for restaurar dados anteriores.

Preencha `composes/utils/lgtp.env` a partir de `lgtp.env.example` em Asgard:
`ASGARD_NETBIRD_IP`, `GRAFANA_ADMIN_USER` e `GRAFANA_ADMIN_PASSWORD`.
Grafana fica atrás do Traefik (`minio-https`) em `https://grafana.sperium.net`
(rede `observabilidade_monitoring`, sem publicar a porta `3000` no host;
configurável via `GRAFANA_DOMAIN` e `GRAFANA_ROOT_URL`). Prometheus publica
`9090` e Loki `3100` **apenas** no IP NetBird. Tempo atende Grafana dentro da rede Docker; os receivers OTLP
continuam internos, sem portas publicadas. Prometheus já inicia com
`--web.enable-remote-write-receiver`; o scrape DNS legado do Swarm foi
removido. As imagens `latest` de Prometheus/Loki/Tempo devem ser fixadas
em versões testadas antes de um deploy duradouro.

```bash
docker compose --env-file composes/utils/lgtp.env \
  -f composes/utils/lgtp.compose.yml config --quiet
```

Depois de verificar endpoints e saúde da stack, cada Alloy do Komodo
precisa receber `HOST_NAME`, `PROMETHEUS_REMOTE_WRITE_URL` e
`LOKI_PUSH_URL` apontando para o IP NetBird **real** de Asgard nas portas
`9090` e `3100` (veja [alloy.md](alloy.md)). Os nós de 1 GiB precisam de
limites ajustados à memória disponível; swap não substitui RAM.
