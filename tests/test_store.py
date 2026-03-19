from __future__ import annotations

import json

import pytest

from vaultforge.exceptions import (
    EntryNotFoundError,
    VaultAlreadyExistsError,
    VaultAuthError,
    VaultIntegrityError,
)
from vaultforge.store import VaultStore


def test_initialize_creates_encrypted_file(tmp_path):
    vault_path = tmp_path / "demo.vf"
    store = VaultStore(vault_path)

    store.initialize("master-pass")

    assert vault_path.exists()
    blob = json.loads(vault_path.read_text(encoding="utf-8"))
    assert blob["format"] == "vaultforge-v1"
    assert "ciphertext" in blob


def test_initialize_twice_fails(tmp_path):
    store = VaultStore(tmp_path / "demo.vf")
    store.initialize("master-pass")
    with pytest.raises(VaultAlreadyExistsError):
        store.initialize("master-pass")


def test_add_list_and_search(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")

    first = store.add_entry(
        "master-pass",
        title="GitHub",
        username="rene",
        password="S3cure!123",
        url="https://github.com",
        notes="main account",
        tags=["work", "dev"],
    )
    second = store.add_entry(
        "master-pass",
        title="Bank",
        username="rene-b",
        password="N0tShared!",
        tags=["finance"],
    )

    items = store.list_entries("master-pass")
    assert {x["id"] for x in items} == {first["id"], second["id"]}

    hits = store.search("master-pass", "finance")
    assert len(hits) == 1
    assert hits[0]["title"] == "Bank"


def test_add_can_generate_password(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")

    entry = store.add_entry(
        "master-pass",
        title="Generated",
        username="u1",
        generate_if_missing=True,
        generated_length=24,
    )

    assert len(entry["password"]) == 24


def test_update_entry_changes_fields(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")
    entry = store.add_entry("master-pass", title="Old", username="u", password="p12345678")

    updated = store.update_entry(
        "master-pass",
        entry["id"],
        title="New",
        notes="updated",
        tags=["a", "a", "b"],
    )

    assert updated["title"] == "New"
    assert updated["notes"] == "updated"
    assert updated["tags"] == ["a", "b"]


def test_remove_entry(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")
    entry = store.add_entry("master-pass", title="X", username="u", password="p12345678")

    store.remove_entry("master-pass", entry["id"])

    assert store.list_entries("master-pass") == []


def test_remove_missing_entry_fails(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")

    with pytest.raises(EntryNotFoundError):
        store.remove_entry("master-pass", "missing-id")


def test_wrong_master_password_fails(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")

    with pytest.raises(VaultAuthError):
        store.list_entries("wrong-pass")


def test_tampered_ciphertext_detected(tmp_path):
    vault_path = tmp_path / "vault.vf"
    store = VaultStore(vault_path)
    store.initialize("master-pass")

    blob = json.loads(vault_path.read_text(encoding="utf-8"))
    blob["ciphertext"] = blob["ciphertext"][:-3] + "AAA"
    vault_path.write_text(json.dumps(blob), encoding="utf-8")

    with pytest.raises((VaultAuthError, VaultIntegrityError)):
        store.list_entries("master-pass")


def test_unicode_roundtrip(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")

    added = store.add_entry(
        "master-pass",
        title="Überblick",
        username="rené",
        password="pässW0rd!",
        notes="测试 + δοκιμή",
    )

    fetched = store.get_entry("master-pass", added["id"])
    assert fetched["title"] == "Überblick"
    assert "测试" in fetched["notes"]


def test_empty_search_returns_all(tmp_path):
    store = VaultStore(tmp_path / "vault.vf")
    store.initialize("master-pass")
    store.add_entry("master-pass", title="A", username="u", password="p12345678")
    store.add_entry("master-pass", title="B", username="u", password="p12345678")

    hits = store.search("master-pass", "")
    assert len(hits) == 2
