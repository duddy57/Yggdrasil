# Orientações para agentes

Este repositório é um laboratório de infraestrutura pessoal. Leia o `README.md` antes de propor mudanças de arquitetura, alocação de serviços ou exposição de portas: ele descreve a finalidade, os nós disponíveis e o modelo de acesso.

## Fluxo de trabalho

- Para um novo nó, siga a sequência pretendida: provisionamento na OCI com Terraform em `terraform/oci/`; configuração com Ansible em `ansible/` (Periphery, NetBird, Alloy e hardening); gerenciamento posterior pelo Komodo. Verifique o que já está automatizado antes de afirmar que a sequência está pronta.
- Mantenha os Compose na categoria adequada: `composes/core/` para serviços indispensáveis, `composes/home/` para serviços do homelab, `composes/prod/` para produção/terceiros e `composes/utils/` para auxiliares. Consulte os arquivos existentes para reproduzir as convenções efetivamente usadas.
- Ao planejar um serviço, confira capacidade **disponível**, não apenas capacidade total dos nós descrita no `README.md`. Declare dependências, consumo de CPU/RAM/disco, persistência, backup, segredos, portas e destino no Komodo; se faltar inventário de uso, marque a decisão como provisória.
- Preserve a separação de rede: Asgard é a interface pública prevista; Muspelheim e Niflheim têm acesso público restrito e serviços internos devem ser alcançados via NetBird e suas políticas. Revise binds, firewall e autenticação antes de expor qualquer porta; um mapeamento `ports` sem IP explícito pode escutar em todas as interfaces.
- Guarde tokens, credenciais e dados persistentes fora do Git. Use variáveis/segredos do ambiente de implantação e documente somente os nomes exigidos, nunca valores.
- Valide mudanças de Compose com `docker compose -f <arquivo> config` usando valores de teste para variáveis obrigatórias; inspecione portas, volumes e limites gerados antes de sugerir deploy. Não aplique Terraform, rode playbooks em máquinas reais ou faça deploy sem autorização explícita.
