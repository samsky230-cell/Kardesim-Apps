"""Verify an already published repository with fdroidserver using a trusted local cert."""
import hashlib,json,sys
from pathlib import Path
from fdroidserver import common,index
from repo import CAT
import shutil
def main():
    base=sys.argv[1].rstrip('/')
    cert=Path(sys.argv[2])
    if not (base.startswith('https://') or base=='http://127.0.0.1:8080'):raise SystemExit('HTTPS adresi kullanın')
    common.config={'jarsigner':shutil.which('jarsigner'),'apksigner':shutil.which('apksigner')}
    fp=hashlib.sha256(cert.read_bytes()).hexdigest().upper()
    url=base+'/fdroid/repo?fingerprint='+fp
    expected={v['package']:set(v['releases'].values()) for v in json.loads(CAT.read_text()).values()}
    for number,api in [(2,index.download_repo_index_v2),(1,index.download_repo_index_v1)]:
        data,_=api(url,verify_fingerprint=True)
        pkgs=data['packages']
        actual={k:(set(v['versions']) if number==2 else {b['hash'] for b in v}) for k,v in pkgs.items()}
        if actual!=expected:raise SystemExit('Yayımlanmış sürümler katalogla farklı')
        print('F-Droid v%d doğrulandı'%number,sorted(actual))
if __name__=='__main__':main()
