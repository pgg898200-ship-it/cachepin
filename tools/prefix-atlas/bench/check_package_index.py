"""Verify the published index layout, release digests and a fresh uv.lock install."""
import hashlib
from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urldefrag
import sys

TOOL = Path(__file__).resolve().parents[1]
SITE = TOOL.parents[1] / "site" / "prefix-atlas"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.append(dict(attrs)["href"])


def links(page):
    parser = Links()
    parser.feed(page.read_text())
    return parser.hrefs


def check_files():
    project = SITE / "simple/prefix-atlas"
    assert links(SITE / "simple/index.html") == ["prefix-atlas/"]
    seen = set()
    for href in links(project / "index.html"):
        path, fragment = urldefrag(href)
        artifact = (project / path).resolve()
        assert artifact.parent == SITE / "dist"
        assert fragment == "sha256=" + hashlib.sha256(artifact.read_bytes()).hexdigest()
        seen.add(artifact.name)
    assert seen == {p.name for p in (SITE / "dist").iterdir() if p.name.endswith((".whl", ".tar.gz"))}


def check_install(work, url):
    (work / "pyproject.toml").write_text(f'''
[project]
name = "index-consumer-test"
version = "0.0.0"
requires-python = ">=3.9"
dependencies = ["prefix-atlas==0.1.0"]

[[tool.uv.index]]
name = "prefix-atlas"
url = "{url}"
explicit = true

[tool.uv.sources]
prefix-atlas = {{ index = "prefix-atlas" }}
''')
    env = {**os.environ, "UV_PYTHON_DOWNLOADS": "never"}
    subprocess.run(["uv", "--no-cache", "lock", "--python", sys.executable],
                   cwd=work, env=env, check=True)
    lock = (work / "uv.lock").read_bytes()
    assert url.rstrip("/").encode() in lock
    subprocess.run(["uv", "--no-cache", "sync", "--frozen", "--no-build", "--python", sys.executable],
                   cwd=work, env=env, check=True)
    assert (work / "uv.lock").read_bytes() == lock
    output = subprocess.check_output([work / ".venv/bin/prefix-atlas",
                                      TOOL / "examples/freeinference-may17.tree",
                                      "--capacities", "8822"], text=True)
    assert output.splitlines()[-1] == "8822,4547539,5684383"


if __name__ == "__main__":
    check_files()
    handler = partial(SimpleHTTPRequestHandler, directory=str(SITE))
    with TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            check_install(Path(tmp), f"http://127.0.0.1:{server.server_port}/simple/")
        finally:
            server.shutdown()
            thread.join()
