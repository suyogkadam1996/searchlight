import hashlib

import pytest

from searchlight import catalogue
from searchlight.catalogue import useful_features


def test_reading(products):
    hamper, tv_stand, wall_decor = products[0], products[7], products[6]
    assert (hamper.id, hamper.department, hamper.rating, hamper.ratings) == (1, "Storage & Organization", 4.5, 12)
    assert tv_stand.kind == "TV Stands, Sideboards"
    assert (wall_decor.department, wall_decor.rating, wall_decor.ratings) == ("Other", None, 0)


def test_no_means_the_product_does_not_have_it():
    assert useful_features("color : gray|drawers : yes|mattress : no|height:39.6|color : gray") == "gray drawers"
    assert useful_features("") == ""


def test_departments(conn):
    found = {name: (number, kinds) for name, number, kinds in catalogue.departments(conn)}
    assert found["Furniture"] == (3, ["Dining Chairs", "Dining Tables", "TV Stands, Sideboards"])
    assert found["Other"] == (1, [])
    assert sum(number for number, _ in found.values()) == 8


def test_kinds_in_a_department(conn):
    assert catalogue.kinds(conn, "lighting") == [("Floor Lamps", 1, "floor lamp")]
    assert catalogue.kinds(conn, "Cars") == []


def test_download_refuses_a_changed_file(tmp_path):
    source, target = tmp_path / "source", tmp_path / "target"
    source.write_bytes(b"products")
    catalogue.download(target, source.as_uri(), hashlib.sha256(b"products").hexdigest())
    assert target.read_bytes() == b"products"
    with pytest.raises(ValueError):
        catalogue.download(target, source.as_uri(), "something else")
    assert not target.exists()
