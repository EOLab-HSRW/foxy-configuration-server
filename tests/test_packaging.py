from pathlib import Path
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib


def test_pyproject_uses_src_layout_and_python_310():
    root = Path(__file__).resolve().parents[1]
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["requires-python"] == ">=3.10"
    assert data["tool"]["setuptools"]["package-dir"] == {"": "src"}


def test_web_assets_are_not_in_server_package():
    root = Path(__file__).resolve().parents[1]
    assert not (root / "docs" / "app.js").exists()
    assert not list((root / "src").rglob("*.html"))
