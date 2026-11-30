from server.config import _web_dir


def touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")


def test_checkout_serves_the_build_not_the_source_page(tmp_path):
    app = tmp_path / "web" / "ide"
    touch(app / "package.json")
    touch(app / "index.html")
    assert _web_dir(tmp_path, "ide") is None  # not built yet
    touch(app / "dist" / "index.html")
    assert _web_dir(tmp_path, "ide") == app / "dist"


def test_deployed_layout(tmp_path):
    assert _web_dir(tmp_path, "ide") is None
    touch(tmp_path / "web" / "ide" / "index.html")
    assert _web_dir(tmp_path, "ide") == tmp_path / "web" / "ide"
