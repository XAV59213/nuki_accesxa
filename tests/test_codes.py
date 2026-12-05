import random
import pytest
from custom_components.nuki_accesxa.codes import (
    generate_code, is_valid_code, managed_name, parse_managed_name, reservation_key,
)


@pytest.mark.parametrize("code", [252525, "345678", 987654, "999999"])
def test_valid_codes(code):
    assert is_valid_code(code)


@pytest.mark.parametrize("code", [123456, 120000, 12345, 1234567, 102030, "abcdef", 125555, 0])
def test_invalid_codes(code):
    assert not is_valid_code(code)


def test_generated_codes_respect_nuki_rules():
    seen = set()
    for _ in range(2000):
        c = generate_code(seen)
        s = str(c)
        assert len(s) == 6 and "0" not in s and not s.startswith("12")
        assert c not in seen
        seen.add(c)


def test_generate_avoids_used_and_trivial():
    for _ in range(500):
        s = str(generate_code())
        assert len(set(s)) > 1
        assert s not in ("456789", "987654")


def test_generate_exhaustion_raises():
    class Dumb(random.Random):
        def choice(self, seq):
            return "5"
    with pytest.raises(RuntimeError):
        generate_code(rng=Dumb())


def test_managed_name_roundtrip_and_privacy():
    key = reservation_key("gite", "UID-1@airbnb.com")
    assert len(key) == 8 and key == reservation_key("gite", "UID-1@airbnb.com")
    assert key != reservation_key("autre", "UID-1@airbnb.com")
    name = managed_name("NA-", key)
    assert name == f"NA-VOY-{key}" and len(name) <= 32
    assert parse_managed_name("NA-", name) == key
    assert parse_managed_name("NA-", "Jean Dupont") is None
    assert parse_managed_name("NA-", "NA-zzzzzzzz") is None
    assert parse_managed_name("NA-", None) is None
    assert parse_managed_name("NA-", f"NA-{key}") == key  # ancien format voyageur
    assert parse_managed_name("NA-", "NA-MEN-" + key) is None  # un profil n'est pas un séjour


def test_prefix_too_long():
    with pytest.raises(ValueError):
        managed_name("x" * 30, "abcdef01")
