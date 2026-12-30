#!/bin/sh
# Önce GitHub'da repo-signing ortamını oluşturun.
set -eu
dir=${1:?Anahtar dizini}
repo=${2:?kullanici/Kardesim-Apps}
test -s "$dir/repo.p12" && test -s "$dir/repo.der" && test -s "$dir/store.pass" || exit 1
if test -e repo.der; then cmp repo.der "$dir/repo.der"; fi
gh auth status >/dev/null 2>&1 || { echo 'gh auth login gerekli'; exit 1; }
base64 <"$dir/repo.p12" | tr -d '\r\n' | gh secret set FDROID_KEYSTORE_B64 --repo "$repo" --env repo-signing
tr -d '\r\n' <"$dir/store.pass" | gh secret set FDROID_STORE_PASS --repo "$repo" --env repo-signing
cp "$dir/repo.der" repo.der
sha256sum repo.der
