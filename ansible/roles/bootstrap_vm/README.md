# bootstrap_vm

Prepara uma VM Debian/Ubuntu recém-criada via SSH público (incluindo imagens
minimalistas sem Python pré-instalado), instala pacotes essenciais de operação,
configura o usuário humano de operações (`yon4n` por padrão) de forma
*headless* usando hash de senha cifrado em `inventory/vault/bootstrap_vm.yml`
e instala o editor Helix (`hx`) detectando automaticamente `x86_64` ou `aarch64`
com verificação obrigatória de `checksum` SHA-256.

Utilizada por `playbooks/bootstrap_vm.yml` antes da role `automation_user`.
