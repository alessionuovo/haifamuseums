from streamlit.testing.v1 import AppTest

app = AppTest.from_file("app.py").run(timeout=20)
assert not app.exception and len(app.button) == 12
app.text_input[0].set_value("Q30527730").run()
assert len(app.button) == 1
app.button[0].click().run()
assert app.query_params["work"] == ["Q30527730"]
for language in ("English", "עברית", "Русский"):
    app.radio[0].set_value(language).run()
    assert not app.exception and app.title[0].value == "טיגריס"
app.button[0].click().run()
assert not app.exception and not app.query_params
