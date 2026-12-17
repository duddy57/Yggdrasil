# Firewall do homelab

> **NÃO APLICAR NESTE INVENTÁRIO.** Este documento descreve políticas do
> ambiente de referência (`asteri-*`/`astrum-*`), não dos nós Yggdrasil. Os
> arquivos em `inventory/policy_examples/` não são `group_vars` ativos, e o grupo
> `firewall_ready` está vazio por escolha. O playbook `firewall.yml` seleciona
> `all`, portanto nem `--limit` nem `firewall_apply=true` devem ser usados antes
> de criar e revisar políticas próprias por host, incluindo SSH de recuperação,
> NetBird, Docker/DOCKER-USER, IPv4/IPv6, portas públicas e rollback.
>
> Em Asgard, autorize apenas serviços públicos intencionais; Muspelheim e
> Niflheim devem manter o acesso interno pela NetBird. Confira as interfaces,
> binds e políticas NetBird **no ambiente real** antes de adaptar os exemplos
> abaixo. Nenhum perfil herdado foi validado para estes três nós.

Implementação em `roles/firewall` com **iptables-nft + systemd**. Sem
`netfilter-persistent`, sem flush global e sem alterar as tabelas Docker/NetBird.
O playbook não participa de `site.yml` ou `bootstrap.yml`.
O perfil anterior já foi aplicado manualmente no `asteri-c`; as regras de grupos
introduzidas nesta alteração **ainda não foram reaplicadas**.

## Inventário por função e serviço

Regras de **exposição pública** são atribuídas por grupos `service_*`
em `inventory/hosts.yml` e definidas no `inventory/group_vars/<grupo>.yml`.
Uma VM pode participar de vários grupos e as listas de portas são somadas,
sem depender da precedência de sobrescrita de variáveis entre grupos.

| Grupo | Membros atuais | Política |
|---|---|---|
| `service_public_ssh` | `asteri-c` | INPUT IPv4 TCP 22; os demais usam SSH via NetBird/wt0 |
| `service_deceive` | `asteri-c` | DOCKER-USER IPv4 UDP 7777, 7778 |
| `service_public_web` | `asteri-is` | DOCKER-USER IPv4 TCP 80, 443 (Traefik, **verificar publicação**) |
| `service_forgejo_ssh` | `asteri-is` | DOCKER-USER IPv4 TCP 222 (SSH do Forgejo via Traefik) |
| `service_netbird_control` | `asteri-is` | DOCKER-USER IPv4 UDP 3478 (STUN direto); TLS/gRPC/relay via Traefik TCP 443 |
| `service_teamspeak` | `astrum-ts` | DOCKER-USER IPv4 UDP 9987 (voz) e TCP 30033 (arquivos) |
| `service_netbird_p2p` | todos os 7 hosts | INPUT IPv4 UDP 51820 (padrão NetBird; validar porta real) |

Essas portas seguem as configurações oficiais:
- [TeamSpeak 6 Docker Compose](https://github.com/teamspeak/teamspeak6-server/blob/main/compose/example-compose-sqlite.yaml):
  voz UDP/9987 e arquivos TCP/30033; ServerQuery e WebQuery não são
  necessários para a conexão de clientes e permanecem privados.
- [NetBird combinado com proxy externo](https://docs.netbird.io/selfhosted/external-reverse-proxy):
  UDP/3478 diretamente no container, enquanto management, signal, relay
  e dashboard são roteados por TCP/443 no Traefik. Não abrir as antigas
  portas legadas de gestão/signal/relay.

Os grupos funcionais `swarm` e `standalone` declaram
`firewall_manage_docker: true`, pois os serviços anunciados são containers
Docker. **Antes de tornar um host firewall_ready**, verificar no ambiente real
que as portas estão publicadas como Docker bridge/ingress (e não host network).
Em host network, a autorização precisa estar em `host_ipv4_*`.

Os grupos funcionais `swarm_managers` e `swarm_workers`
já existem. A política atual aceita entrada IPv4 por VPN (`wt0`/`wg0`)
quando configurada no perfil do host; **isso não significa abrir Swarm
para a internet**. As portas de malha interna são 2377/TCP (managers),
7946/TCP+UDP e 4789/UDP; antes de restringir a VPN por serviço,
criar uma política de grupo específica para essas portas.

**Implantação em lote:** os sete servidores permanentes estão nos grupos
`firewall_ready`, `netbird_peers` e `service_netbird_p2p`. O playbook
**primeiro executa o preflight em todos os hosts sem instalar nada**;
só depois começa o deploy com `serial: 1` e `any_errors_fatal: true`.
Se uma verificação falhar, a aplicação não começa; se um host falhar
durante o deploy, os demais não são alterados.

Todos preservam tráfego em `wt0` (e `wg0` quando existente), inclusive
Docker/Swarm. SSH 22 público permanece autorizado apenas em `asteri-c`;
nos outros o acesso SSH deve ser feito por NetBird. A porta UDP 51820
do NetBird é o padrão, mas **não é obrigatória para clientes comuns**
e pode ser diferente por peer; a abertura favorece P2P em servidores
com porta fixa, não garante conexão direta. Se faltar arquivo de política
de algum grupo `service_*`, o preflight informa e bloqueia o lote.

A interface pública é detectada pela rota IPv4 padrão, via
`ansible_facts.default_ipv4.interface`. Pode ser sobrescrita em
`host_vars` como exceção, mas `wg0`/`wt0` são rejeitadas.
Portas IPv6 públicas permanecem fechadas até definição explícita em grupos.

## Perfil inicial: asteri-c

- Host IPv4: INPUT DROP; loopback, estabelecidas, ICMP, wg0, wt0, SSH 22 na interface pública detectada.
- Host IPv6: INPUT DROP; loopback, estabelecidas, ICMPv6; sem VPN/SSH IPv6.
- DOCKER-USER IPv4: conexões estabelecidas, wg0/wt0, UDP 7777/7778
  via --ctorigdstport; DROP do restante originado da interface pública.
- DOCKER-USER IPv6: DROP de encaminhamentos vindos da interface pública.
- ACLs NetBird continuam independentes na tabela nft `ip netbird`.

## Como aplicar (somente após revisar políticas e acesso de emergência)

```bash
./scripts/validate.sh
# Inventário inteiro, validado antes do primeiro deploy:
uv run ansible-playbook playbooks/firewall.yml -e firewall_apply=true

# Opcional: executar somente um servidor:
uv run ansible-playbook playbooks/firewall.yml --limit asteri-c -e firewall_apply=true
```

Exige iptables/ip6tables com `(nf_tables)` e política INPUT `ACCEPT` ou
`DROP` em IPv4 e IPv6, além de confirmação explícita `firewall_apply=true`.
A primeira aplicação em hosts com `INPUT ACCEPT` instala as regras próprias
antes de alterar a política padrão para `DROP`.
Se o Docker é gerenciado, ele precisa estar ativo com DOCKER-USER nas duas famílias.
A role recusa serviços `nftables.service` ou `netfilter-persistent` ativos.

Antes de aplicar, confira `iptables -S`, `ip6tables -S`, `nft -a list ruleset`,
acesso SSH/NetBird/WireGuard e disponibilidade do console do provedor.
Faça backup dos rulesets apenas para auditoria; **não** restaure snapshots
globais contendo regras dinâmicas de Docker e NetBird.

## Atalho em /srv

A instalação real permanece em `/usr/local/libexec/asteri-firewall`, com
acesso opcional por `/srv/firewall` (link simbólico gerenciado pela role).
A unit systemd continua usando o caminho real, sem alterações no serviço.
Se `/srv/firewall` já existir como pasta ou apontar para outro local, a role
interrompe a execução sem sobrescrevê-lo.

```bash
ls -ld /srv/firewall
readlink -f /srv/firewall
```

## Persistência e rollback

- `asteri-firewall.service`: aplica INPUT antes do Docker, no boot.
- `asteri-firewall-docker.service`: WantedBy=docker.service, After=docker.service.
  Reaplica DOCKER-USER quando Docker for iniciado/reiniciado via systemd.
- Os scripts constroem cadeias alternadas ASTERI, sem limpar cadeias ativas.
- A role agenda rollback transitório por `systemd-run` antes da mudança.
  Após teste de acesso SSH, a role cancela o timer.
- Antes de agendar o timer, a role salva em
  `/run/asteri-firewall-input-policy` (root:root, 0600) as políticas INPUT
  IPv4/IPv6 que encontrou no início da aplicação.
- Se o timer disparar, remove os hooks ASTERI e **restaura as políticas INPUT
  anteriores (ACCEPT ou DROP)**; não limpa as cadeias nem as tabelas Docker/NetBird.
- Após sucesso no SSH, cancela o timer e remove o snapshot.
- Um snapshot anterior pendente bloqueia novo deployment até inspeção manual.
- **Não reinicie a máquina durante a janela de rollback**, pois o timer e
  o snapshot em `/run` são transitórios.
- Se precisar reverter em definitivo, **não basta executar**
  `rollback.sh` sem argumentos: ele remove hooks, mas mantém política INPUT.
  Para restaurar ACCEPT/DROP é preciso o snapshot da execução original;
  depois desabilite units novas e restaure a unit anterior (backup Ansible).

```bash
sudo systemctl status asteri-firewall asteri-firewall-docker
sudo systemctl status asteri-firewall-rollback.timer
sudo iptables -S INPUT
sudo iptables -S DOCKER-USER
sudo ip6tables -S DOCKER-USER
sudo /usr/local/libexec/asteri-firewall/rollback.sh
```

**Adoção do asteri-c:** o script antigo permanece no disco, mas a unit
é substituída. As regras legadas existentes em DOCKER-USER permanecem
deliberadamente. O DROP antigo pode impedir futuras portas liberadas no
perfil novo; trate a limpeza legada numa manutenção posterior e controlada.
Não execute o script antigo após a adoção, pois ele faz flush global.

## Checklist antes da primeira execução geral

- A role aceita **INPUT ACCEPT ou DROP** em IPv4/IPv6. Hosts com INPUT ACCEPT
  recebem os hooks de permissão e bloqueio antes da mudança da política
  para DROP; o rollback temporário restaura os valores originais.
- Todos os peers precisam apresentar interface `wt0`; caso contrário,
  o preflight aborta, preservando o acesso remoto.
- Docker precisa estar rodando com DOCKER-USER IPv4/IPv6 em cada nó.
- Confirmar portas publicadas diretamente pelo host vs pelo Docker, além
  do modo ingress/host do Swarm (80/443). Grupos não alteram publicação Docker.
- Se o NetBird usar WireGuard/ICE em porta diferente da 51820, adequar a
  política `service_netbird_p2p` antes de aplicar.
- A validação de SSH feita pelo Ansible não verifica todos os serviços
  publicados (Traefik, TeamSpeak etc.); testar esses serviços após o deploy.

A role permanece separada do bootstrap/site e mantém a unit systemd
anterior no backup do Ansible. Docker Swarm deve continuar com iptables-nft,
sem trocar para o backend nftables experimental.
