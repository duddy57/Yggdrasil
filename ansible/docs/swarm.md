# Docker Swarm

## Entrypoints não destrutivos

O agregado `playbooks/swarm.yml` é deliberadamente somente leitura/status. Ele
não pode inicializar um cluster novo e imediatamente executar joins sem que o
operador confirme a identidade criada:

```bash
ansible-playbook playbooks/swarm.yml \
  -e swarm_expected_cluster_id=<ClusterID>
```

O fluxo é explicitamente em duas etapas. Para um cluster novo, primeiro execute
a inicialização sem `swarm_expected_cluster_id`:

```bash
ansible-playbook playbooks/swarm/init.yml
```

Depois obtenha o `ClusterID` no bootstrap manager, verifique-o
independentemente e execute cada join com esse valor obrigatório:

```bash
ansible-playbook playbooks/swarm/join_managers.yml \
  -e swarm_expected_cluster_id=<ClusterID>

ansible-playbook playbooks/swarm/join_workers.yml \
  -e swarm_expected_cluster_id=<ClusterID>
```

Para consultar o estado de um cluster existente, também forneça o ID esperado:

```bash
ansible-playbook playbooks/swarm/status.yml \
  -e swarm_expected_cluster_id=<ClusterID>
```

O host em `swarm_bootstrap_manager` deve ser único e também pertencer a
`swarm_managers`. Mantenha sempre um número **ímpar** de managers (ex.: 3) em
`swarm_managers` para preservar o quorum Raft ótimo. Quando `ansible_host` é um
FQDN NetBird (`*.astrum.go`), a role anuncia automaticamente a interface
`wt0` (`swarm_network_interface`) em `advertise_addr`/`data_path_addr` e usa o
`ansible_host` do manager de bootstrap como destino de `join`. Docker precisa
estar preparado pelo `playbooks/bootstrap.yml`. Tokens são protegidos com
`no_log` e joins repetidos são no-op quando o estado já corresponde. Em qualquer
operação sobre um Swarm ativo/reutilizado, `swarm_expected_cluster_id` não pode
ficar vazio e deve corresponder ao ID descoberto.

## Descomissionamento isolado

O fluxo destrutivo não é importado por `swarm.yml`, não altera inventário e só
aceita um host que esteja em `swarm_managers` ou `swarm_workers` e não seja o
bootstrap manager. Execute apenas
`playbooks/destructive/swarm_decommission.yml` depois de revisar o alvo:

```bash
SWARM_DECOMMISSION_TARGET=worker01 \
SWARM_EXPECTED_CLUSTER_ID=<ClusterID> \
SWARM_EXPECTED_NODE_ID=<NodeID> \
SWARM_REMOVE_CONFIRMATION="REMOVE:worker01:<NodeID>" \
ansible-playbook playbooks/destructive/swarm_decommission.yml \
  -e swarm_confirm_remove=true \
  -e swarm_allow_destructive_changes=true
```

As confirmações devem corresponder exatamente ao host e ao NodeID. Para `force`,
adicione `SWARM_DECOMMISSION_MODE=force`,
`SWARM_FORCE_DATA_LOSS_CONFIRMATION="FORCE-DATA-LOSS:worker01:<NodeID>"` e
`-e swarm_force_data_loss_ack=true`. Para aceitar apenas um manager restante,
adicione `-e swarm_allow_single_manager=true` e
`SWARM_SINGLE_MANAGER_ACK="ALLOW-SINGLE-MANAGER:<NodeID>"` após revisão de
quorum.

O modo graceful drena antes de remover; force pode perder dados em trânsito.
Cluster ID, NodeID, hostname e quorum são validados. O inventário não é
editado: após uma remoção, atualize `inventory/hosts.yml` manualmente e faça
uma revisão independente.
