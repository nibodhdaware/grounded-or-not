"""Optional UI tests. Install requirements.txt alongside pytest to run them."""

from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def rendered_html(app):
    return "".join(element.proto.body for element in app.get("html"))


def test_examples_and_edits():
    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    assert "Unsupported" in rendered_html(app)
    app.selectbox[0].select("Contradiction").run()
    assert "Contradicted" in rendered_html(app)
    app.text_area[1].set_value("").run()
    assert app.warning
    assert not app.subheader
    app.button[0].click().run()
    assert not app.warning
    assert "Contradicted" in rendered_html(app)


def test_required_facts_and_literal_text():
    app = AppTest.from_file(str(APP)).run()
    app.text_area[2].set_value("Customers pay for return shipping.").run()
    assert app.text[0].value == "Customers pay for return shipping."
    app.text_area[1].set_value("Customers pay for return shipping. <b>Extra</b>").run()
    assert app.success
    assert "&lt;b&gt;Extra" in rendered_html(app)
