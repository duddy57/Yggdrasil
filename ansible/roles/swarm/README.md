# swarm

Implementa operações declarativas e idempotentes do Docker Swarm (`status`,
`init`, `join_manager`, `join_worker` e `decommission`), exigindo validação
explícita de `ClusterID` em qualquer cluster ativo, protegendo tokens com
`no_log` e isolando o descomissionamento com proteções de quorum e alvo único.
