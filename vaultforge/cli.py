from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

from .exceptions import EntryNotFoundError, VaultError
from .passwords import DEFAULT_ALPHABET, generate_password
from .store import VaultStore


def _resolve_master(args: argparse.Namespace) -> str:
    if args.master:
        return args.master
    return getpass.getpass("Master password: ")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vaultforge", description="VaultForge Core CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="Create a new vault")
    init_p.add_argument("--vault", required=True)
    init_p.add_argument("--master", default="")

    add_p = sub.add_parser("add", help="Add a new credential entry")
    add_p.add_argument("--vault", required=True)
    add_p.add_argument("--master", default="")
    add_p.add_argument("--title", required=True)
    add_p.add_argument("--username", required=True)
    add_p.add_argument("--password", default="")
    add_p.add_argument("--generate", action="store_true")
    add_p.add_argument("--length", type=int, default=20)
    add_p.add_argument("--url", default="")
    add_p.add_argument("--notes", default="")
    add_p.add_argument("--tag", action="append", default=[])

    list_p = sub.add_parser("list", help="List entries")
    list_p.add_argument("--vault", required=True)
    list_p.add_argument("--master", default="")

    show_p = sub.add_parser("show", help="Show one entry")
    show_p.add_argument("--vault", required=True)
    show_p.add_argument("--master", default="")
    show_p.add_argument("--id", required=True)

    find_p = sub.add_parser("find", help="Search entries")
    find_p.add_argument("--vault", required=True)
    find_p.add_argument("--master", default="")
    find_p.add_argument("--query", required=True)

    update_p = sub.add_parser("update", help="Update one entry")
    update_p.add_argument("--vault", required=True)
    update_p.add_argument("--master", default="")
    update_p.add_argument("--id", required=True)
    update_p.add_argument("--title")
    update_p.add_argument("--username")
    update_p.add_argument("--password")
    update_p.add_argument("--url")
    update_p.add_argument("--notes")
    update_p.add_argument("--tag", action="append")

    rm_p = sub.add_parser("remove", help="Delete one entry")
    rm_p.add_argument("--vault", required=True)
    rm_p.add_argument("--master", default="")
    rm_p.add_argument("--id", required=True)

    gp_p = sub.add_parser("genpass", help="Generate password")
    gp_p.add_argument("--length", type=int, default=20)
    gp_p.add_argument("--alphabet", default=DEFAULT_ALPHABET)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "genpass":
        print(generate_password(length=args.length, alphabet=args.alphabet))
        return 0

    vault = VaultStore(Path(args.vault))
    master = _resolve_master(args)

    try:
        if args.command == "init":
            vault.initialize(master)
            print(f"created: {args.vault}")
            return 0

        if args.command == "add":
            entry = vault.add_entry(
                master,
                title=args.title,
                username=args.username,
                password=args.password or None,
                url=args.url,
                notes=args.notes,
                tags=args.tag,
                generate_if_missing=args.generate,
                generated_length=args.length,
            )
            print(json.dumps({"id": entry["id"], "title": entry["title"]}, ensure_ascii=False))
            return 0

        if args.command == "list":
            entries = vault.list_entries(master)
            redacted = [
                {
                    "id": e["id"],
                    "title": e["title"],
                    "username": e["username"],
                    "url": e["url"],
                    "tags": e["tags"],
                }
                for e in entries
            ]
            print(json.dumps(redacted, ensure_ascii=False))
            return 0

        if args.command == "show":
            entry = vault.get_entry(master, args.id)
            print(json.dumps(entry, ensure_ascii=False))
            return 0

        if args.command == "find":
            hits = vault.search(master, args.query)
            print(json.dumps(hits, ensure_ascii=False))
            return 0

        if args.command == "update":
            entry = vault.update_entry(
                master,
                args.id,
                title=args.title,
                username=args.username,
                password=args.password,
                url=args.url,
                notes=args.notes,
                tags=args.tag,
            )
            print(json.dumps({"updated": entry["id"]}, ensure_ascii=False))
            return 0

        if args.command == "remove":
            vault.remove_entry(master, args.id)
            print(json.dumps({"removed": args.id}, ensure_ascii=False))
            return 0

        parser.error("Unknown command")
        return 2
    except (VaultError, ValueError, EntryNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
