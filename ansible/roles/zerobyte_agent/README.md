# Agente Zerobyte

Instala o binário oficial v0.46.0 (x64/ARM64), validando SHA-256, e registra o serviço systemd com o instalador oficial. A reconciliação local do JSON preserva a credencial persistente e não a transfere ao controlador Ansible. O playbook usa todo o grupo periphery, incluindo asteri-is. Agentes registrados manualmente são adotados sem renovar o token. Não faz upgrade ou troca a identidade de uma instalação existente.

## Uso

No controlador Ansible, a partir da raiz do repositório:

```bash
git pull
ansible-playbook playbooks/zerobyte_agent.yml --limit asteri-mm
ansible-playbook playbooks/zerobyte_agent.yml
```

Se usar o ambiente uv do repositório, prefixe os comandos ansible-playbook com uv run.

Para cada host ainda não registrado, abra Settings > Organization > Machines > Connect machine, use o nome do inventário e cole o código quando o playbook solicitar. O código é tratado com no_log e entrada oculta. Gere-o naquele momento: é descartável e tem validade curta. O playbook roda um host por vez. Se a inscrição falhar, confira logs e estado no painel antes de emitir um novo código; não exclua ou rotacione credenciais existentes automaticamente.

A API v0.46.0 exige sessão de navegador de owner/admin para agents.manage; uma API key não tem essa permissão. O modo automático opcional utiliza uma sessão administrativa temporária, sem persistir cookies. É possível fornecer um mapa zerobyte_agent_enrollment_codes via vars criptografadas, mas os códigos expiram e não devem ser commitados.

### Inscrição automática

Abra o Zerobyte como owner/admin na organização correta. Nas ferramentas de desenvolvedor do navegador (F12), aba Rede/Network, recarregue a página e selecione uma requisição do próprio domínio zerobyte.astrum.app.br. Em Request Headers, copie somente o valor de Cookie, sem o nome do cabeçalho. Não compartilhe esse valor com terceiros, não coloque no histórico do shell nem em arquivos.

```bash
ansible-playbook playbooks/zerobyte_agent.yml -e zerobyte_agent_auto_enroll=true
```

Cole o cookie no prompt oculto uma única vez. As chamadas HTTPS são delegadas ao controlador Ansible, sem redirecionamentos e sem logs dos segredos. O código é gerado imediatamente antes da inscrição de cada host novo. Se já existir uma máquina com o mesmo nome no painel mas sem configuração local, o playbook para para evitar duplicatas ou rotação acidental; confira o estado e use o modo manual. Encerre a sessão do Zerobyte ao terminar. Se a sessão expirar, execute novamente; agentes já configurados são preservados. Use o modo manual se não desejar transferir a sessão ao controlador Ansible.

## Pastas e operação

Por padrão, exige `/srv/docker/volumes` (docker_root do inventário) e autoriza também os seguintes diretórios quando existirem no host:

- `/srv/backups`
- `/srv/docker/secrets`
- `/srv/docker/env_files`
- `/srv/docker/config`
- `/srv/scripts`

Os caminhos dentro da raiz Docker respeitam docker_root do inventário. Ajuste zerobyte_agent_roots para raízes obrigatórias e zerobyte_agent_optional_roots para adicionais opcionais; use uma lista vazia nesta última para desativar a inclusão opcional. Diretórios opcionais ausentes ou links simbólicos na folha final são ignorados, sem criar diretórios nem modificar suas permissões. Raízes obrigatórias ausentes continuam causando falha. Autorizar uma pasta não cria um Source ou job de backup. Proteja o acesso ao controlador e armazene backups de secrets e env_files em repositórios criptografados com acesso restrito.

 A role acrescenta apenas pastas ausentes, preservando IDs, permissões e pastas existentes. Reinicia o serviço apenas se houver alteração nas pastas; a segunda execução não deve registrar agentes novamente nem reiniciar serviços estáveis. Para manter o estado, execute novamente sem zerobyte_agent_auto_enroll=true quando todos os agentes estiverem registrados. Evite rodar a reconciliação durante backups ativos.

Valide no painel que a máquina aparece online e configure apenas origens de backup necessárias. Não faça cópia de volumes de bancos ativos sem dump ou snapshot consistente. Não há jobs nem credenciais de B2 configurados por esta role.

```bash
sudo systemctl status zerobyte-agent
sudo zerobyte-agent folders list
sudo zerobyte-agent logs --follow
```

Para versões futuras, valide compatibilidade com o controlador e atualize os checksums de release antes de alterar a versão. Agentes existentes não são atualizados automaticamente pela role.

Fontes: https://github.com/nicotsx/zerobyte/releases/tag/v0.46.0 e https://github.com/nicotsx/zerobyte/blob/v0.46.0/app/lib/permission-policy.ts .
