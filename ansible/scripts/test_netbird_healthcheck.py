#!/usr/bin/env python3
"""Regressão offline do healthcheck e da identidade NetBird (sem acesso a peers)."""

from pathlib import Path
import re
import unittest

import yaml
from jinja2.nativetypes import NativeEnvironment


TASKS = yaml.safe_load(
    (Path(__file__).resolve().parents[1] / "roles/netbird/tasks/main.yml").read_text()
)
ENV = NativeEnvironment()
ENV.tests["match"] = lambda value, pattern: re.match(pattern, value) is not None
ENV.filters["regex_findall"] = lambda value, pattern: re.findall(pattern, value)
ENV.filters["bool"] = bool


def task(name):
    return next(item for item in TASKS if item["name"] == name)


def evaluate(expression, **variables):
    return ENV.from_string(expression).render(**variables)


class NetBirdHealthcheckTest(unittest.TestCase):
    def test_initial_health_and_idempotence_with_real_detail_output(self):
        detail = (
            "Management: Connected\nSignal: Connected\n"
            "FQDN: asgard.netbird.cloud\n"
        )
        initial = task("Extrair dados do estado inicial sem expor a resposta")[
            "ansible.builtin.set_fact"
        ]
        fqdn = evaluate(
            initial["netbird_initial_fqdn"],
            netbird_initial_status={"stdout": detail, "rc": 0},
        )
        self.assertEqual(fqdn, "asgard.netbird.cloud")
        self.assertNotIn("Daemon status:", detail)
        ready_expression = initial["netbird_initial_status_ready"]
        fqdn_valid_expression = task("Avaliar validade do FQDN inicial do NetBird")[
            "ansible.builtin.set_fact"
        ]["netbird_initial_fqdn_valid"]
        registration_expression = task("Definir necessidade de registro com setup-key")[
            "ansible.builtin.set_fact"
        ]["netbird_registration_required"]
        identity_guard = task("Recusar peer registrado com identidade NetBird inesperada")[
            "ansible.builtin.assert"
        ]["that"][0]
        for rc, initial_fqdn, needs_registration, identity_allowed in (
            (0, fqdn, False, True),
            (1, fqdn, True, True),
            (0, "", True, False),
            (0, "wrong.netbird.cloud", False, False),
        ):
            with self.subTest(rc=rc, fqdn=initial_fqdn):
                ready = evaluate(
                    ready_expression, netbird_initial_ready={"rc": rc}
                )
                valid = evaluate(
                    fqdn_valid_expression, netbird_initial_fqdn=initial_fqdn
                )
                self.assertEqual(
                    evaluate(
                        "{{ " + identity_guard + " }}",
                        netbird_initial_status_ready=ready,
                        netbird_initial_fqdn=initial_fqdn,
                        netbird_expected_fqdn="asgard.netbird.cloud",
                    ),
                    identity_allowed,
                )
                self.assertEqual(
                    evaluate(
                        registration_expression,
                        netbird_initial_status_ready=ready,
                        netbird_initial_fqdn_valid=valid,
                    ),
                    needs_registration,
                )

    def test_cli_checks_and_final_fqdn_validation(self):
        for name, mode in (
            ("Verificar prontidão inicial do NetBird sem falhar", "ready"),
            ("Validar saúde final do NetBird", "startup"),
        ):
            with self.subTest(task=name):
                check = task(name)
                self.assertEqual(
                    check["ansible.builtin.command"]["argv"],
                    ["netbird", "status", "--check", mode],
                )
                self.assertIs(check["changed_when"], False)
                self.assertIs(check["no_log"], True)
        self.assertIs(
            task("Verificar prontidão inicial do NetBird sem falhar")["failed_when"], False
        )
        final = task("Validar saúde final do NetBird")
        self.assertEqual(final["until"], "netbird_final_health.rc == 0")
        self.assertEqual(final["retries"], 12)
        self.assertEqual(final["delay"], 5)
        self.assertLess(
            TASKS.index(final), TASKS.index(task("Consultar FQDN final do NetBird"))
        )
        detail = task("Consultar FQDN final do NetBird")
        self.assertEqual(
            detail["ansible.builtin.command"]["argv"],
            ["netbird", "status", "--detail"],
        )
        fqdn_expression = task("Extrair FQDN do estado final")["ansible.builtin.set_fact"][
            "netbird_fqdn"
        ]
        self.assertEqual(
            evaluate(
                fqdn_expression,
                netbird_status_result={"stdout": "FQDN: asgard.netbird.cloud\n"},
            ),
            "asgard.netbird.cloud",
        )
        self.assertIn(
            "netbird_expected_fqdn",
            " ".join(task("Validar FQDN extraído do estado final")["ansible.builtin.assert"]["that"]),
        )
        self.assertEqual(
            task("Registrar VM no NetBird usando setup-key somente quando necessário")[
                "when"
            ][1],
            "netbird_registration_required | bool",
        )


if __name__ == "__main__":
    unittest.main()
