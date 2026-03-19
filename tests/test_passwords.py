import pytest

from vaultforge.passwords import generate_password


def test_generate_password_length_and_charset():
    pwd = generate_password(length=18, alphabet="abc123")
    assert len(pwd) == 18
    assert set(pwd).issubset(set("abc123"))


def test_generate_password_requires_min_length():
    with pytest.raises(ValueError):
        generate_password(length=4)


def test_generate_password_requires_alphabet():
    with pytest.raises(ValueError):
        generate_password(length=12, alphabet="")
