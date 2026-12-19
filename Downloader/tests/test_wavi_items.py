"""Short key names, as musicians write them."""

import pytest

from src.ui.wavi.items import FileItem, short_key
from src.ui.wavi.list_model import FileModel


@pytest.mark.parametrize(("name", "short"), [
    ("A# major", "A♯"), ("F# minor", "F♯m"), ("C major", "C"), ("A minor", "Am"), ("", ""), ("Am", "Am"),
])
def test_short_key(name, short):
    assert short_key(name) == short


def test_a_key_can_be_searched_with_the_sharp_on_the_keyboard(qapp):
    model = FileModel()
    model.set_items([FileItem("One", key="F♯m"), FileItem("Two", key="F")])
    model.set_query("f#m")
    assert [item.title for item in model.shown] == ["One"]
