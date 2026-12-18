#!/bin/sh
set -eu

root=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
version=0.12.13
case "$(uname -m)" in
    x86_64|amd64) arch=x86_64 ;;
    arm64|aarch64) arch=aarch64 ;;
    *) echo "Unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac
case "$(uname -s)" in
    Darwin) host=$arch-apple-darwin ;;
    Linux) host=$arch-unknown-linux-gnu ;;
    *) echo "Use build.cmd on Windows or build.sh on Linux and macOS" >&2; exit 1 ;;
esac
case "$host" in
    x86_64-unknown-linux-gnu) sha=745765a3b6e360ad76743599ae5c42e9278c7edf8bbff9fc76d05bf2623a04dd ;;
    aarch64-unknown-linux-gnu) sha=2eaa5d94f5db7b3a1a092156b9420459e42ab0217d917fe74a876309cef9b5e9 ;;
    x86_64-apple-darwin) sha=5e287ef61cb6a9b61b3a83fef124fd143e400468a7dac794230147a810e17119 ;;
    aarch64-apple-darwin) sha=7e6ddb9316acc00f2296c82ff4d99977870ee34b2f0ddcae9444d714db9364ed ;;
esac

tools=$root/.work/tools/$host
uv=$tools/uv-$version/uv
export TMPDIR=$root/.work
if [ ! -x "$uv" ]; then
    mkdir -p "$tools/uv-$version"
    stage=$(mktemp -d "$tools/download.XXXXXXXX")
    trap 'rm -rf "$stage"' EXIT
    echo "Downloading uv $version"
    url=https://github.com/astral-sh/uv/releases/download/$version/uv-$host.tar.gz
    if command -v curl >/dev/null; then
        curl -fLsS --retry 3 "$url" -o "$stage/uv.tar.gz"
    else
        wget -O "$stage/uv.tar.gz" "$url"
    fi
    if command -v sha256sum >/dev/null; then
        digest=$(sha256sum < "$stage/uv.tar.gz")
    else
        digest=$(shasum -a 256 < "$stage/uv.tar.gz")
    fi
    [ "${digest%% *}" = "$sha" ] || { echo 'uv archive checksum mismatch' >&2; exit 1; }
    tar -xzf "$stage/uv.tar.gz" -C "$stage" "uv-$host/uv"
    mv "$stage/uv-$host/uv" "$uv"
    rm -rf "$stage"
    trap - EXIT
fi

export UV_PYTHON_INSTALL_DIR=$tools/python UV_PYTHON_BIN_DIR=$tools/bin
export UV_CACHE_DIR=$tools/cache UV_PROJECT_ENVIRONMENT=$tools/venv
if [ "$#" -eq 1 ] && [ "$1" = --gui ] && [ "$(uname -s)" = Darwin ]; then
    exec "$uv" run --project "$root" --locked --managed-python --python 3.12 --no-build --no-dev python "$root/build_gui.py" "$uv"
fi
options=
for arg in "$@"; do
    case "$arg" in --generate-only|--help|-h) options=--no-dev ;; esac
done
exec "$uv" run --project "$root" --locked --managed-python --python 3.12 --no-build $options python "$root/build.py" "$@"
