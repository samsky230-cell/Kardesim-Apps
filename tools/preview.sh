#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
base=$(pwd)
work=$(mktemp -d)
trap 'python3 -c "import shutil,sys;shutil.rmtree(sys.argv[1])" "$work"' EXIT
sh "$base/tools/key.sh" "$work/temp-key"
cd "$base"
python3 tools/repo.py prepare --base http://127.0.0.1:8080 --work "$work/build" --cert "$work/temp-key/repo.der"
FDROID_KEYSTORE_B64=$(base64 <"$work/temp-key/repo.p12"|tr -d '\r\n') FDROID_STORE_PASS=$(cat "$work/temp-key/store.pass") python3 tools/sign.py "$work/build"
python3 tools/site.py "$work/build" "$work/site" "$work/temp-key/repo.der"
cd "$work/site"
sha256sum -c SHA256SUMS
python3 -m http.server 8080 --bind 127.0.0.1
