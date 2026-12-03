# Rebuild the Cutstream 0.2.0 Linux wheel

The input is the [published source archive](https://pgg-cutstream.tancurl3.chatgpt.site/pgg_cutstream-0.2.0.tar.gz). This wheel targets the CPython 3.12 ABI and x86-64 Linux with glibc 2.34 or newer. The build host used Debian 13, GCC/G++ 14.2.0, CPython 3.12.16, setuptools 84.2.1, wheel 0.48.0, auditwheel 6.4.2 and patchelf 0.17.2.4. Equivalent builds on other toolchains may differ in bytes. Start in an empty directory with these tools and Python development headers available.

```sh
set -eu
archive=pgg_cutstream-0.2.0.tar.gz
curl -fsSLO "https://pgg-cutstream.tancurl3.chatgpt.site/$archive"
echo "0ab30eda1873369d934d49fb3556c6472020076d56df8113552681d27f6f1590  $archive" | sha256sum -c -
export CC=gcc CXX=g++ CFLAGS=-g0 CXXFLAGS=-g0 SOURCE_DATE_EPOCH=1704067200
python -m pip wheel --no-index --no-deps --no-cache-dir --no-build-isolation -w build "$archive"
auditwheel repair --plat manylinux_2_34_x86_64 -w dist build/*.whl
auditwheel show dist/*.whl
sha256sum dist/*.whl
```

On the recorded builder, two uncached builds and repairs produced SHA-256 `c2865dc66a1da082776e515712412e14af159b69933df5346000b9af072571df`. Verify the installed distribution against the tests shipped in the source archive:

```sh
python -m venv runtime
runtime/bin/python -m pip install --no-index --no-deps --only-binary=:all: dist/*.whl
tar xzf "$archive"
runtime/bin/python -m unittest discover -s pgg_cutstream-0.2.0/tests -p test_python.py
runtime/bin/python pgg_cutstream-0.2.0/examples/verify_conformance.py
```
