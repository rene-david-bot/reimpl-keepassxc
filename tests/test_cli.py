from __future__ import annotations

import json

from vaultforge.cli import main


def test_cli_init_add_list_flow(tmp_path, capsys):
    vault = tmp_path / "cli.vf"

    assert main(["init", "--vault", str(vault), "--master", "master-pass"]) == 0
    assert main(
        [
            "add",
            "--vault",
            str(vault),
            "--master",
            "master-pass",
            "--title",
            "GitLab",
            "--username",
            "rene",
            "--password",
            "Qwerty!234",
            "--tag",
            "work",
        ]
    ) == 0

    out = capsys.readouterr().out.splitlines()
    entry_json = json.loads(out[-1])
    entry_id = entry_json["id"]

    assert main(["show", "--vault", str(vault), "--master", "master-pass", "--id", entry_id]) == 0
    show_out = capsys.readouterr().out.splitlines()
    shown = json.loads(show_out[-1])
    assert shown["title"] == "GitLab"

    assert main(["list", "--vault", str(vault), "--master", "master-pass"]) == 0
    list_out = capsys.readouterr().out.splitlines()
    items = json.loads(list_out[-1])
    assert len(items) == 1


def test_cli_genpass(capsys):
    assert main(["genpass", "--length", "12"]) == 0
    output = capsys.readouterr().out.strip()
    assert len(output) == 12


def test_cli_error_wrong_password(tmp_path, capsys):
    vault = tmp_path / "cli.vf"
    assert main(["init", "--vault", str(vault), "--master", "master-pass"]) == 0

    rc = main(["list", "--vault", str(vault), "--master", "bad-pass"])
    assert rc == 1
    err = capsys.readouterr().err
    assert "error:" in err
