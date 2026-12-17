# periphery

Gerencia declarativamente o ciclo de vida do agente Komodo Periphery (`install`,
`upgrade`, `configure`, `reonboard` e `remove`) sem executar scripts remotos mutáveis:

- Baixa diretamente o binário oficial versionado (`x86_64` ou `aarch64`) em
  diretório temporário privado (`/root`) com verificação obrigatória de
  `checksum` SHA-256.
- Renderiza `/etc/komodo/periphery.config.toml` com permissão restrita `0600`
  (`root:root`) e `no_log: true`, sem jamais expor `--onboarding-key` em `argv`.
- Carrega credenciais cifradas de `inventory/vault/periphery.yml` (Ansible
  Vault), mantendo suporte opcional a variáveis extras/ambiente para automação.
