# Yggdrasil

Esse repositorio é a minha fonte de estudos com infra, sempre que quero ver/testa uma nova ferramenta, basta subir o compose e ja era, a ideia é sempre que nescessario adicionar uma nova maquina: criar um playbook do terraform para provisionar a maquina e roda o ansible para adicionar o periphery, conectar no netbird, adicionar o alloy e fazer o hardening da maquina assim todo o controle fica pelo manager do komodo.

## 📁 Estrutura do Repositório

O repo segue uma estrutura que me faz lembrar rapidamente do que é cada serviço, exemplo o eu sei que tudo em `core` é obrigatorio.

```text
.
├── ansible/            # Playbooks e roles para hardening e configuração dos nós
├── composes/           # Stacks Docker Compose organizados por escopo/ambiente
│   ├── core/           # Serviços base (reverse proxy, VPN/mesh, secrets, auth)
│   ├── home/           # Serviços locais do homelab
│   ├── prod/           # Stacks em produção ou uso de terceiros, sem muita carga
│   └── utils/          # Ferramentas auxiliares e utilitários
├── observabilidade/    # Arquivos de configuração da stack de monitoramento, logs e traces (Grafana, Prometheus, Loki, Tempo, Alloy)
└── terraform/          # Provisionamento de infraestrutura como código (IaC) na OCI
```

## Maquinas

Atualmente conto com 3 servidores da oracle, infelizmente a renda não permite coisas muito avançadas, mas tenho tbm um R2 para os backups e uma maquina fisica que uso como servidor local, para minhas arr stack.
Como o repositorio se chama Yggdrasil da mitologia nordica, as maquinas não podia ser diferente, estou nomeando elas por mundos nordicos

### Asgard:

Config: - 4 Vcpu - 24GB Ram - 100GB SSD

### Muspelheim:

Config: - 1 Vcpu - 1GB Ram - 50GB SSD

### Niflheim:

Config: - 1 Vcpu - 1GB Ram - 50GB SSD

### Midgard(Servidor local):

Config: - 4 Cores - 8GB Ram - 100GB HD

## Controle

Como a ideia é bloquea as conexões da internet com os nó mais fracos, deixando apenas o nó asgard como interface com a internet, eu optei por configura o iptables e ufw delas restigindo todo acesso pelo ip publico da maquina, apenas o ssh que esta restrito ao meu IP, mas ainda assim tem como acessar os serviços nela(alloy, meu app de finanças e meu fluffychat que uso para monitoramento e automações), para isso foi nescessario configura uma vpn/rede mesh, passei pelo wireguard, tailscale e agr to usando o netbird, e acho que não vou trocar ele é muito bom, simples, rapido e opensource, assim eu so acesso o ip do nó fornecido por ele com a porta por exemplo `100.xxx.xxx.xx:8000` assim consigo limitar o acesso a que usa o meu netbird mas tbm pela interface dele posso limitar se podem acessar esse serviço.

BOOTSTRAP_VM_NAME=muspelheim BOOTSTRAP_PUBLIC_ADDRESS="$MUSPELHEIM_IP" BOOTSTRAP_SSH_HOST_PUBLIC_KEY="$(< ~/.ssh/muspelheim_host_ed25519.pub)" BOOTSTRAP_SSH_USER=ubuntu BOOTSTRAP_SSH_PRIVATE_KEY_FILE="$HOME/.ssh/oci_vps" ANSIBLE_AUTOMATION_PUBLIC_KEY="$(< ~/.ssh/ansible_ed25519.pub)" BOOTSTRAP_INTERACTIVE_PASSWORD=true uv run ansible-playbook playbooks/bootstrap_vm.yml