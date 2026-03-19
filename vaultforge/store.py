from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .crypto_layer import decrypt_payload, encrypt_payload
from .exceptions import (
    EntryNotFoundError,
    VaultAlreadyExistsError,
    VaultNotFoundError,
)
from .passwords import generate_password


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class VaultStore:
    path: Path

    def initialize(self, master_password: str) -> None:
        if self.path.exists():
            raise VaultAlreadyExistsError(f"Vault already exists: {self.path}")

        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "meta": {
                "created_at": utc_now(),
                "updated_at": utc_now(),
                "schema": "vaultforge-core-1",
            },
            "entries": [],
        }
        self._write_payload(payload, master_password)

    def load(self, master_password: str) -> dict[str, Any]:
        if not self.path.exists():
            raise VaultNotFoundError(f"Vault not found: {self.path}")
        encrypted = json.loads(self.path.read_text(encoding="utf-8"))
        return decrypt_payload(encrypted, master_password)

    def save(self, payload: dict[str, Any], master_password: str) -> None:
        payload.setdefault("meta", {})["updated_at"] = utc_now()
        self._write_payload(payload, master_password)

    def add_entry(
        self,
        master_password: str,
        title: str,
        username: str,
        password: str | None = None,
        url: str = "",
        notes: str = "",
        tags: list[str] | None = None,
        generate_if_missing: bool = False,
        generated_length: int = 20,
    ) -> dict[str, Any]:
        if not title.strip():
            raise ValueError("title is required")
        if not username.strip():
            raise ValueError("username is required")

        payload = self.load(master_password)
        effective_password = password
        if not effective_password and generate_if_missing:
            effective_password = generate_password(generated_length)
        if not effective_password:
            raise ValueError("password is required unless generate_if_missing is true")

        now = utc_now()
        entry = {
            "id": str(uuid.uuid4()),
            "title": title.strip(),
            "username": username.strip(),
            "password": effective_password,
            "url": url.strip(),
            "notes": notes.strip(),
            "tags": sorted(set((tags or []))),
            "created_at": now,
            "updated_at": now,
        }
        payload.setdefault("entries", []).append(entry)
        self.save(payload, master_password)
        return entry

    def list_entries(self, master_password: str) -> list[dict[str, Any]]:
        payload = self.load(master_password)
        return sorted(payload.get("entries", []), key=lambda x: x.get("title", "").lower())

    def get_entry(self, master_password: str, entry_id: str) -> dict[str, Any]:
        for item in self.list_entries(master_password):
            if item["id"] == entry_id:
                return item
        raise EntryNotFoundError(f"Entry not found: {entry_id}")

    def update_entry(self, master_password: str, entry_id: str, **changes: Any) -> dict[str, Any]:
        payload = self.load(master_password)
        entries = payload.get("entries", [])
        for item in entries:
            if item["id"] == entry_id:
                for key in ["title", "username", "password", "url", "notes"]:
                    if key in changes and changes[key] is not None:
                        item[key] = str(changes[key]).strip()
                if "tags" in changes and changes["tags"] is not None:
                    item["tags"] = sorted(set(changes["tags"]))
                item["updated_at"] = utc_now()
                self.save(payload, master_password)
                return item
        raise EntryNotFoundError(f"Entry not found: {entry_id}")

    def remove_entry(self, master_password: str, entry_id: str) -> None:
        payload = self.load(master_password)
        entries = payload.get("entries", [])
        kept = [item for item in entries if item.get("id") != entry_id]
        if len(kept) == len(entries):
            raise EntryNotFoundError(f"Entry not found: {entry_id}")
        payload["entries"] = kept
        self.save(payload, master_password)

    def search(self, master_password: str, query: str) -> list[dict[str, Any]]:
        query_l = query.strip().lower()
        if not query_l:
            return self.list_entries(master_password)

        hits: list[dict[str, Any]] = []
        for item in self.list_entries(master_password):
            haystack = " ".join(
                [
                    item.get("title", ""),
                    item.get("username", ""),
                    item.get("url", ""),
                    item.get("notes", ""),
                    " ".join(item.get("tags", [])),
                ]
            ).lower()
            if query_l in haystack:
                hits.append(item)
        return hits

    def _write_payload(self, payload: dict[str, Any], master_password: str) -> None:
        encrypted = encrypt_payload(payload, master_password)
        self.path.write_text(json.dumps(encrypted, indent=2) + "\n", encoding="utf-8")
