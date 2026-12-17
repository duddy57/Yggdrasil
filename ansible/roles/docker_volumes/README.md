# docker_volumes

Valida e provisiona diretórios de volumes bind em `{{ docker_root }}/volumes/`
sem seguir links simbólicos, rejeitando nomes duplicados ou colisões entre
caminhos ancestrais e aplicando propriedade/permissões explícitas apenas na
folha final.

Utilizada pelo ponto de entrada `playbooks/volumes.yml`.
