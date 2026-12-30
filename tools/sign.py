#!/usr/bin/env python3
"""Sign only prepared F-Droid indexes. No APK or private material in the output."""
import base64, hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
import yaml
from repo import require,sha

def sign(work):
    os.umask(0o077)
    repo=work/'repo'
    config=yaml.safe_load((work/'config.yml').read_text())
    pub=bytes.fromhex(config['repo_pubkey'])
    key=base64.b64decode(os.environ.pop('FDROID_KEYSTORE_B64'),validate=True)
    password=os.environ.pop('FDROID_STORE_PASS')
    require(password and len(key)>0,'İmzalama sırları eksik')
    entry=json.loads((repo/'entry.json').read_text())
    require(entry['index']['sha256']==sha(repo/'index-v2.json'),'İndeks özeti hatalı')
    with tempfile.TemporaryDirectory(prefix='fdroid-sign-') as temp:
        private=Path(temp)
        stage=private/'repo'
        stage.mkdir()
        for name in ['index_unsigned.jar','entry.json','index-v2.json','index-v1.json']:
            shutil.copyfile(repo/name,stage/name)
        keystore=private/'repo.p12'
        keystore.write_bytes(key)
        der=subprocess.check_output(['keytool','-exportcert','-alias','repo','-keystore',str(keystore),
            '-storepass:env','REPO_STORE_PASS'],env={**os.environ,'REPO_STORE_PASS':password})
        require(der==pub,'Depo sertifikası eşleşmiyor')
        config.update(keystore=str(keystore),keystorepass=password,keypass=password)
        (private/'config.yml').write_text(yaml.safe_dump(config,allow_unicode=True))
        shutil.copyfile(work/'icon.png',private/'icon.png')
        subprocess.run(['fdroid','signindex'],cwd=private,check=True)
        for filename in ['index.jar','index-v1.jar','entry.jar']:
            shutil.copyfile(stage/filename,repo/filename)
    print('SHA-256',hashlib.sha256(pub).hexdigest().upper())

if __name__=='__main__':sign(Path(sys.argv[1]).resolve())
