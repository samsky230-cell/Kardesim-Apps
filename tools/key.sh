#!/bin/sh
set -eu
umask 077
dir=${1:?Yeni, depo dışında bir anahtar klasörü belirtin}
python3 - "$dir" <<'CHECK'
import sys
from pathlib import Path
d=Path(sys.argv[1])
if not d.is_absolute() or d.resolve().is_relative_to(Path.cwd().resolve()):
    sys.exit('Proje dışındaki bir dizinin tam yolunu verin.')
CHECK
mkdir -m 700 "$dir"
cd "$dir"
python3 -c 'import secrets;print(secrets.token_urlsafe(36))' >store.pass
keytool -genkeypair -alias repo -keystore repo.p12 -storetype PKCS12 -storepass:file store.pass -keyalg RSA -keysize 4096 -sigalg SHA256withRSA -validity 10950 -dname "CN=Kardesim Apps Repository"
keytool -exportcert -alias repo -keystore repo.p12 -storepass:file store.pass -file repo.der
sha256sum repo.der
