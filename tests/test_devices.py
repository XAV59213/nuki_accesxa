"""Libellés des appareils : logement / compte Nuki Web / serrure (module pur, fr et en). Données fictives."""

import pytest

from custom_components.nuki_accesxa.devices import account_model, home_model, lock_model
from custom_components.nuki_accesxa.messages import MESSAGES


def test_home_label_only_says_primary_or_rental():
    assert home_model("fr", True) == ("Maison principale", "primary_home")
    assert home_model("fr", False) == ("Location", "rental_home")
    assert home_model("en", True) == ("Primary home", "primary_home")
    assert home_model("en-GB", False) == ("Rental", "rental_home")
    assert home_model("es", True)[0] == "Primary home"  # langue inconnue : anglais
    assert home_model("de", True)[0] == "Hauptwohnsitz" and home_model("de", False)[0] == "Vermietung"
    assert home_model("it", True)[0] == "Residenza principale" and home_model("it", False)[0] == "Affitto"
    assert home_model("nl", True)[0] == "Hoofdwoning" and home_model("nl", False)[0] == "Verhuur"


def test_account_has_its_own_translated_model():
    assert account_model("fr") == ("Compte Nuki Web", "nuki_web_api")
    assert account_model("en") == ("Nuki Web account", "nuki_web_api")
    homes = {MESSAGES[l][f"model_home_{k}"] for l in ("fr", "en") for k in ("primary", "rental")}
    assert account_model("fr")[0] not in homes and account_model("en")[0] not in homes


@pytest.mark.parametrize("lang,expected", [("fr", "Smart Lock Pro (5e gén.)"), ("en", "Smart Lock Pro (5th gen)")])
def test_lock_shows_its_real_model(lang, expected):
    assert lock_model(lang, {"type_name": "smartlock_5", "variant": "pro"}) == (expected, "smartlock_5")


def test_lock_models_cover_every_nuki_type_and_variant():
    from custom_components.nuki_accesxa.nuki_map import DEVICE_TYPES, PRODUCT_VARIANTS
    locks = {l: {k: v for k, v in MESSAGES[l].items() if k.startswith("model_lock_")} for l in ("fr", "en")}
    assert set(locks["fr"]) == set(locks["en"])
    for name in DEVICE_TYPES.values():
        assert lock_model("fr", {"type_name": name})[0] != name or name == "smartlock"  # modèle traduit
    for variant in PRODUCT_VARIANTS.values():
        assert f"model_lock_smartlock_5_{variant}" in locks["fr"]
    assert lock_model("fr", {"type_name": "smartlock_4_5", "variant": "pro"}) == ("smartlock_4_5 (pro)", "smartlock_4_5")  # inconnu : brut
    assert lock_model("fr", {}) == ("smartlock", "smartlock") and lock_model("en", None)[1] == "smartlock"
    assert lock_model("en", {"type_name": "smartlock_5", "variant": "mini"})[0] == "Smart Lock (5th gen) (mini)"  # variante future
    for label in (*locks["fr"].values(), *locks["en"].values()):
        assert "Location" not in label and "Maison principale" not in label
