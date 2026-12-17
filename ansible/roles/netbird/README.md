# netbird

Instala o cliente oficial NetBird via APT, registra o host quando desconectado
utilizando `netbird_setup_key` proveniente do Ansible Vault (com `no_log` e
remoção garantida do arquivo temporário) e valida o FQDN publicado contra a
identidade aprovada.

Utilizada por `playbooks/netbird.yml` com `-i inventory/onboarding.yml`.
