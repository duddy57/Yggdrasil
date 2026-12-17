# Swap nas VMs de 1 GiB

`playbooks/swap.yml` atua somente no grupo `low_memory`:
Niflheim e Muspelheim. Asgard não participa. O playbook cria `/swapfile`
de **3 GiB**, `root:root` e `0600`, registra em `/etc/fstab`, ativa
sem reboot e persiste `vm.swappiness=10`.

Swap reduz a chance de OOM durante picos, mas **não equivale a RAM**.
Uso contínuo de swap pode deixar a VM muito lenta e consome disco/IO do
volume de boot. Confirme RAM e disco **disponíveis**, não apenas a
capacidade nominal. O preflight exige ext4 ou XFS na raiz e pelo menos
4 GiB livres antes de criar o arquivo. Se `/swapfile` já existe com
tamanho/assinatura incompatível, a role falha sem substituir dados.
Não inclua `/swapfile` em backups ou sincronizações de dados.

Para aplicar um host por vez, após conferir acesso SSH e sudo pela NetBird:

```bash
uv run ansible-playbook playbooks/swap.yml --limit niflheim \
  --private-key "$HOME/.ssh/ansible_ed25519"
```

Repita com `--limit muspelheim` somente após o onboarding desse host.
Confira depois com `free -h` e `swapon --show`; não execute `swapoff`
num nó de 1 GiB sem avaliar memória em uso, pois pode provocar OOM.
