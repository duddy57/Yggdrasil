# Volumes bind do Docker

O ponto de entrada `playbooks/volumes.yml` orquestra a role `docker_volumes`
para validar e criar diretórios de volumes bind em `{{ docker_root }}/volumes/`
sem seguir links simbólicos.

## Execução

É obrigatório restringir o alvo com `--limit` (ou `-e limit=<host>` em
integrações como Semaphore) e informar `bind_volumes` como lista YAML ou string
JSON não vazia:

```bash
ansible-playbook playbooks/volumes.yml \
  --limit astrum-ts \
  -e 'bind_volumes=[{"name":"app/data","uid":1000,"gid":1000,"mode":"0750"}]'
```

## Garantias de segurança

- Valida `docker_root` absoluto e sem componentes `..`.
- Rejeita nomes duplicados e colisões em que um volume seja ancestral de outro.
- Inspeciona as bases `{{ docker_root }}` e `{{ docker_root }}/volumes` e cada
  prefixo intermediário com `follow: false`, recusando links simbólicos ou
  arquivos regulares.
- Cria diretórios intermediários com `root:root` (`0755`) e aplica `uid`, `gid`
  e `mode` solicitados exclusivamente no diretório final.
