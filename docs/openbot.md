# OpenBot no Asgard

Stack Docker Compose **standalone** em `composes/home/openbot.compose.yml` para
executar o servidor OpenBot (`ghcr.io/openbot-hub/openbot`) sem portas de
entrada expostas, acompanhada do perfil seccomp oficial em
`composes/home/openbot.seccomp.json`.

## Destino no Komodo e pré-requisitos

- **Nó recomendado (provisório):** **Asgard** (`aarch64` / `linux/arm64`,
  arquitetura suportada oficialmente pela imagem `ghcr.io/openbot-hub/openbot`).
  Muspelheim e Niflheim (1 GiB RAM) não comportam `shm_size: 1g` mais o
  ambiente Electron/Chromium; Midgard (8 GiB RAM local) é uma alternativa
  opcional se o consumo de RAM em Asgard ficar apertado.
- **Capacidade disponível (decisão provisória):** meça CPU, RAM e disco
  **disponíveis** em Asgard (`free -h`, `df -h /`) antes de implantar — não use
  apenas a capacidade total do `README.md`. Os limites definidos no Compose são:
  - `cpus: 2.0`
  - `mem_limit: 4g` (lembrando que `/dev/shm` de `1g` conta dentro desse teto,
    deixando ~3 GiB úteis — faixa de até 2 turnos concorrentes no OpenBot)
  - Logs `json-file` rotacionados em `3 × 20m`
  Sem inventário de uso real do host, essa alocação permanece **provisória**.
- **Perfil seccomp:** `composes/home/openbot.seccomp.json` permite as chamadas
  de user namespaces (`clone`/`unshare`) exigidas pelo sandbox do
  Electron/Chromium sem desabilitar o sandbox nem usar `privileged: true`.

## Rede, portas e dependências

- **Portas:** nenhuma porta de entrada é publicada no host (sem `ports:`). O
  OpenBot opera via conexões de saída para servidores de conta, provedores de
  LLM e relay/TURN.
- **Firewall/DNS/Traefik:** não exige rotas no Traefik (`minio-https`),
  registros DNS novos nem regras de entrada no firewall. Apenas saída normal
  para a Internet.
- **Dependências:** nenhuma stack interna obrigatória (não depende de
  PostgreSQL, MinIO ou Redis).

## Persistência, segredos e backup

- O volume Docker nomeado `openbot-data` (montado em `/data`) armazena estado
  da instância e credenciais/sessão geradas após o login. Trate o conteúdo como
  **sensível** e nunca versione dados ou tokens no Git.
- O backup/restauração desse volume ainda **não está automatizado**; planeje
  estratégia de backup antes de depender de dados persistentes críticos.
- Nenhuma credencial precisa ficar no repositório; o login é feito
  interativamente após subir o container (ou via `OPENBOT_CLAIM` no ambiente
  privado do Komodo, se optar por provisionamento headless).

## Deploy no Komodo

1. Crie uma **stack Git standalone** no servidor **Asgard** apontando para
   `composes/home/openbot.compose.yml`.
   - **Não cole o YAML em modo inline:** o caminho relativo
     `seccomp=./openbot.seccomp.json` exige que ambos os arquivos
     (`openbot.compose.yml` e `openbot.seccomp.json`) estejam juntos no mesmo
     checkout Git.
2. Configure o ambiente privado da stack no Komodo:

   | Variável | Obrigatória | Descrição |
   |---|---|---|
   | `OPENBOT_VERSION` | Sim | Tag fixada de release (ex.: `v0.90.0`). Evite `:latest`. |
   | `TZ` | Não | Fuso horário (padrão: `America/Sao_Paulo`). |

3. Faça o deploy somente após validar a configuração abaixo e conferir recursos
   livres no nó.

## Validação e pós-deploy

Valide localmente antes do deploy (usando uma tag de teste):

```sh
OPENBOT_VERSION=v0.90.0 docker compose \
  -f composes/home/openbot.compose.yml config --format json |
  jq '{name, volumes, openbot: {
    image: .services.openbot.image,
    ports: .services.openbot.ports,
    shm_size: .services.openbot.shm_size,
    stop_grace_period: .services.openbot.stop_grace_period,
    security_opt: .services.openbot.security_opt,
    volumes: .services.openbot.volumes,
    cpus: .services.openbot.cpus,
    mem_limit: .services.openbot.mem_limit,
    logging: .services.openbot.logging
  }}'
```

Após subir no Komodo (em Asgard, via SSH):

1. Autentique a instância (substitua `<container>` pelo nome real criado pelo
   Komodo, ex.: `openbot-openbot-1`):

   ```sh
   sudo docker exec -it <container> openbot login
   ```

   *(Em modo headless para vincular a outra conta, use `openbot login --claim`.)*

2. Confira saúde, teto de memória e estado da fila:

   ```sh
   sudo docker exec <container> openbot status
   ```

   Esperado: teto efetivo de `4 GiB` (ou menor se o host tiver menos livre) e
   nível de memória `ok`.

3. Confirme que nenhuma porta de entrada foi publicada:

   ```sh
   sudo docker ps --filter name=openbot --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
   ```
