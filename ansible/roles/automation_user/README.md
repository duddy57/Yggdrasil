# automation_user

Cria e protege a conta Linux dedicada à automação Ansible (`ansible` por padrão),
configurando chave pública SSH exclusiva, `sudo` sem senha validado por `visudo`
e bloqueio isolado de autenticação por senha via drop-in em
`/etc/ssh/sshd_config.d/90-automation-<user>.conf` validado por `sshd -t`.

Utilizada por `playbooks/bootstrap_vm.yml` na preparação inicial de novas VMs.
