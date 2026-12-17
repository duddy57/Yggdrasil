# docker

Instala e valida os pacotes oficiais do Docker Engine em hosts Debian/Ubuntu e
configura os diretórios base de dados em `{{ docker_root }}`.

Gerencia `/etc/docker/daemon.json` com `log-driver: json-file` e `log-opts`
`max-size: "20m"` e `max-file: "3"` para novos containers. Preserva outras
chaves e opções, mas falha se já houver um `log-driver` diferente ou JSON
inválido. Valida a configuração proposta com `dockerd --validate --config-file`
antes de gravar, e faz backup do arquivo existente ao alterá-lo. O host
precisa ter um `dockerd` com suporte a `--validate`; caso contrário, a escrita
é recusada.

Na instalação inicial, a role grava a configuração após instalar os pacotes e
reinicia/inicia o serviço uma vez antes das validações finais, inclusive se o
APT o iniciou automaticamente. Assim, os defaults já estão ativos antes dos
novos workloads. Em hosts com Docker previamente instalado, a role **não
reinicia nem recarrega Docker**: a alteração só passa a valer após um restart
autorizado do daemon. Containers existentes precisam ser recriados para
receber os novos defaults de logging.

Utilizada por `playbooks/bootstrap.yml` para os grupos `swarm` e `standalone`.
