#!/usr/bin/env python3
"""Validação offline de shell renderizado sem executar iptables."""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
ROLE = ROOT / "roles/firewall"
defaults = yaml.safe_load((ROLE / "defaults/main.yml").read_text())
# Fixture sintética: testa os templates sem atribuir políticas públicas aos nós.
context = defaults | {
    "firewall_public_interface": "eth0",
    "firewall_ipv4_vpn_interfaces": ["wt0"],
    "firewall_docker_ipv4_vpn_interfaces": ["wt0"],
}
inventory = yaml.safe_load((ROOT / "inventory/hosts.yml").read_text())

def groups_for_host(hostname: str) -> set[str]:
    """Obtém grupos diretos/ancestrais usando o inventário real."""
    matches: set[str] = set()

    def visit(name: str, node: dict) -> bool:
        # Ansible aceita referências a grupos existentes com valor YAML nulo.
        node = node or inventory["all"]["children"].get(name) or {}
        hit = hostname in (node.get("hosts") or {})
        for child, child_data in (node.get("children") or {}).items():
            hit = visit(child, child_data) or hit
        if hit:
            matches.add(name)
        return hit

    visit("all", inventory["all"])
    return matches

port_names = {
    "host_ipv4_tcp": "firewall_host_public_ipv4_tcp_ports",
    "host_ipv4_udp": "firewall_host_public_ipv4_udp_ports",
    "host_ipv6_tcp": "firewall_host_public_ipv6_tcp_ports",
    "host_ipv6_udp": "firewall_host_public_ipv6_udp_ports",
    "docker_ipv4_tcp": "firewall_docker_public_ipv4_tcp_ports",
    "docker_ipv4_udp": "firewall_docker_public_ipv4_udp_ports",
    "docker_ipv6_tcp": "firewall_docker_public_ipv6_tcp_ports",
    "docker_ipv6_udp": "firewall_docker_public_ipv6_udp_ports",
}

# A exposição futura exige revisão explícita deste teste e validação das políticas.
all_hosts = set(inventory["all"]["hosts"])
if all_hosts != {"asgard", "niflheim", "muspelheim"}:
    raise SystemExit(f"Hosts standalone inesperados: {all_hosts}")
for hostname in sorted(all_hosts):
    memberships = groups_for_host(hostname)
    if "standalone" not in memberships or "netbird_peers" not in memberships:
        raise SystemExit(f"Host fora dos grupos standalone/NetBird: {hostname}")
    if "firewall_ready" in memberships:
        raise SystemExit(f"Host prematuramente marcado firewall_ready: {hostname}")
    if any(group.startswith("service_") for group in memberships):
        raise SystemExit(f"Host prematuramente em grupo de exposição: {hostname}")

if not {"wt0"}.issubset(context["firewall_ipv4_vpn_interfaces"]):
    raise SystemExit("Fixture deve preservar SSH em wt0")
if not {"wt0"}.issubset(context["firewall_docker_ipv4_vpn_interfaces"]):
    raise SystemExit("Fixture deve preservar Docker em wt0")

playbook = yaml.safe_load((ROOT / "playbooks/firewall.yml").read_text())
if len(playbook) != 2 or playbook[1].get("serial") != 1:
    raise SystemExit("É obrigatório preflight geral e deploy com serial: 1")
if not all(p.get("any_errors_fatal") is True for p in playbook):
    raise SystemExit("O lote deve parar se qualquer host falhar")
if playbook[0]["tasks"][0]["ansible.builtin.import_role"]["tasks_from"] != "preflight":
    raise SystemExit("O preflight global deve executar antes do deploy")
if playbook[1]["tasks"][0]["ansible.builtin.import_role"]["tasks_from"] != "deploy":
    raise SystemExit("O deploy não deve executar durante preflight global")

# Validar definições de serviços mesmo enquanto seus grupos estão vazios.
for group in sorted(g for g in inventory["all"]["children"] if g.startswith("service_")):
    filename = ROOT / "inventory/policy_examples" / f"{group}.yml"
    if not filename.is_file():
        raise SystemExit(f"Política de grupo ausente: {filename}")
    cfg = yaml.safe_load(filename.read_text())
    policy = cfg.get(f"firewall_policy_{group}")
    if not isinstance(policy, dict) or not policy:
        raise SystemExit(f"Política vazia ou inválida: {filename}")
    for key, ports in policy.items():
        if key not in port_names or not isinstance(ports, list):
            raise SystemExit(f"Regra inválida em {filename}: {key}")
        if any(type(p) is not int or not (1 <= p <= 65535) for p in ports):
            raise SystemExit(f"Porta inválida em {filename}: {key}={ports}")

environment = Environment(
    loader=FileSystemLoader(str(ROLE / "templates")),
    undefined=StrictUndefined,
    trim_blocks=True,
)
environment.filters["quote"] = shlex.quote

for name in ("host.sh.j2", "docker.sh.j2", "rollback.sh.j2"):
    rendered = environment.get_template(name).render(**context)
    subprocess.run(["bash", "-n"], input=rendered, text=True, check=True)
    if "iptables -F INPUT" in rendered or "iptables -F DOCKER-USER" in rendered:
        raise SystemExit(f"Flush global proibido em {name}")
    print(f"OK: {name}")

# Regressões de segurança da migração INPUT ACCEPT → DROP.
preflight = yaml.safe_load((ROLE / "tasks/preflight.yml").read_text())
assert "Exigir backend nft e políticas INPUT válidas" in [
    t["name"] for t in preflight
]
rollback_tasks = yaml.safe_load((ROLE / "tasks/deploy.yml").read_text())
assert any(
    "Salvar políticas INPUT anteriores para rollback" == t.get("name")
    for group in rollback_tasks if isinstance(group, dict)
    for t in group.get("block", [])
)
assert any(
    "Apagar snapshot depois de cancelar o rollback" == t.get("name")
    for group in rollback_tasks if isinstance(group, dict)
    for t in group.get("block", [])
)

# Validação de sintaxe e política de restauração por IPv4 e IPv6, sem root.
import os
import tempfile

rollback_script = environment.get_template("rollback.sh.j2").render(**context)
with tempfile.TemporaryDirectory() as tmp:
    tmpdir = Path(tmp)
    stub = tmpdir / "iptables"
    log = tmpdir / "calls.log"
    stub.write_text(
        "#!/bin/sh\n"
        'echo "$(basename "$0") $*" >> "$FIREWALL_TEST_LOG"\n'
        'case "$*" in\n'
        '  *" -C "*) exit 1 ;;\n'
        'esac\n'
        "exit 0\n"
    )
    stub.chmod(0o755)
    (tmpdir / "ip6tables").symlink_to(stub)
    script = tmpdir / "rollback.sh"
    script.write_text(rollback_script)
    script.chmod(0o750)
    snapshot = tmpdir / "input-policy"
    snapshot.write_text("IPv4=ACCEPT\nIPv6=DROP\n")
    env = os.environ | {
        "PATH": str(tmpdir) + os.pathsep + os.environ["PATH"],
        "FIREWALL_TEST_LOG": str(log),
    }
    subprocess.run(
        [str(script), "--restore-input-policies", str(snapshot)],
        env=env, check=True, capture_output=True, text=True
    )
    calls = log.read_text()
    if "iptables -w 5 -P INPUT ACCEPT" not in calls:
        raise SystemExit("Rollback não restaurou INPUT IPv4 ACCEPT")
    if "ip6tables -w 5 -P INPUT DROP" not in calls:
        raise SystemExit("Rollback não restaurou INPUT IPv6 DROP")
    log.write_text("")
    snapshot.write_text("IPv4=INVALID\nIPv6=DROP\n")
    failed = subprocess.run(
        [str(script), "--restore-input-policies", str(snapshot)],
        env=env, capture_output=True, text=True
    )
    if failed.returncode == 0 or log.read_text():
        raise SystemExit("Snapshot inválido deve falhar antes de alterar firewall")
    log.write_text("")
    subprocess.run([str(script)], env=env, check=True, capture_output=True)
    if " -P INPUT " in log.read_text():
        raise SystemExit("Rollback manual sem snapshot não pode mudar INPUT")
print("OK: rollback restaura ACCEPT/DROP somente com snapshot válido")

# Regressão: evitar a variável interna 'vars', removida no ansible-core 2.24.
preflight_source = (ROLE / "tasks/preflight.yml").read_text()
if "vars['firewall_policy_'" in preflight_source or "in vars" in preflight_source:
    raise SystemExit("Uso depreciado do dicionário interno vars em preflight.yml")
if "lookup('ansible.builtin.vars', 'firewall_policy_' ~ item" not in preflight_source:
    raise SystemExit("Políticas dinâmicas devem usar ansible.builtin.vars lookup")
print("OK: políticas de grupo usam vars lookup sem avisos de depreciação")
