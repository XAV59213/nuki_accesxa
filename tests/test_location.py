from custom_components.nuki_accesxa.location import build_links, location_info


def test_links_prefer_coordinates():
    links = build_links("1 rue de l'Exemple", 45.0, 5.0)
    assert links["google_maps"] == "https://www.google.com/maps/search/?api=1&query=45.000000,5.000000"
    assert links["waze"] == "https://waze.com/ul?ll=45.000000,5.000000&navigate=yes"
    assert links["apple_maps"].startswith("https://maps.apple.com/?ll=45.000000,5.000000&q=")
    assert " " not in links["apple_maps"]


def test_links_fall_back_to_address():
    links = build_links("1 rue de l'Exemple, Ville", None, None)
    assert "query=1%20rue%20de%20l%27Exemple%2C%20Ville" in links["google_maps"]
    assert links["waze"].startswith("https://waze.com/ul?q=")
    assert links["apple_maps"].startswith("https://maps.apple.com/?q=")


def test_no_location_gives_empty_links():
    assert build_links(None, None, None) == {}
    info = location_info(None, None, None)
    assert info == {"address": None, "latitude": None, "longitude": None, "links": {}}


def test_invalid_coordinates_are_ignored():
    info = location_info("Exemple", 123.0, 5.0)
    assert info["latitude"] is None and "query=Exemple" in info["links"]["google_maps"]


def test_location_info_block():
    info = location_info("Exemple", "45.5", "5.25")
    assert info["latitude"] == 45.5 and info["longitude"] == 5.25 and info["address"] == "Exemple"
