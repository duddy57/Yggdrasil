#!/usr/bin/env python3
"""Render an isolated onboarding inventory from `terraform output -json public_ips`."""

import ipaddress
import json
import sys

import yaml


HOSTS = ("asgard", "muspelheim", "niflheim")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def main():
    try:
        values = json.load(sys.stdin, object_pairs_hook=unique_object)
        if not isinstance(values, dict) or set(values) != set(HOSTS):
            raise ValueError("expected exactly asgard, muspelheim, niflheim")
        hosts = {}
        for name in HOSTS:
            value = values[name]
            if not isinstance(value, str):
                raise ValueError(f"{name}: expected an IPv4 address string")
            address = ipaddress.IPv4Address(value)
            if not address.is_global or address.is_reserved or address.is_private:
                raise ValueError(f"{name}: not a usable public IPv4 address")
            hosts[name] = {"ansible_host": str(address)}
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"Invalid Terraform public_ips output: {exc}", file=sys.stderr)
        return 1

    sys.stdout.write(
        "# Generated from Terraform public_ips; onboarding only. "
        "Review DNS and SSH host keys before connecting.\n"
    )
    yaml.safe_dump(
        {"all": {"children": {"onboarding": {"hosts": hosts}}}},
        sys.stdout,
        sort_keys=False,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
