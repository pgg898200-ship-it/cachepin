"""Replay llm-tokenizer 2.0.0's stop_sequence_search workload on Linux."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
URL = "https://static.crates.io/crates/llm-tokenizer/llm-tokenizer-2.0.0.crate"
SHA256 = "4971f3ba833726b7c110bb1fadbfd547fc594ff1dee061ae94c43026aa7b2f5f"


def main():
    with urlopen(URL, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("upstream crate checksum mismatch")
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        name = "llm-tokenizer-2.0.0/benches/stop_sequence_search.rs"
        source = archive.extractfile(name).read().decode()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        functions = work / "upstream.rs"
        functions.write_text(source[source.index("fn find_stop_sequence_naive"):source.index("#[expect(")])
        subprocess.run([os.environ.get("CXX", "c++"), "-O3", "-DNDEBUG", "-std=c++17",
                        "-I", HERE.parents[1] / "include", "-c", HERE / "native.cpp",
                        "-o", work / "native.o"], check=True)
        subprocess.run(["ar", "rcs", work / "libcutbulk.a", work / "native.o"], check=True)
        subprocess.run(["cargo", "rustc", "--locked", "--release", "--target-dir", work,
                        "--", "-L", f"native={work}", "-l", "static=cutbulk", "-l", "dylib=stdc++"],
                       cwd=HERE, env={**os.environ, "UPSTREAM_FUNCTIONS": str(functions)}, check=True)
        subprocess.run([work / "release/bulk-search"], check=True)


if __name__ == "__main__":
    main()
