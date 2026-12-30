#!/usr/bin/env python3
"""Kardeşim Apps: APK kaydı, doğrulama ve imzasız indeks."""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
CAT=ROOT/'catalog.json'
APKS=ROOT/'apks'
SLOTS={'hava':'Hava Durumu Kardeşim','huzur':'Huzur Zikirmatik','iptv':'IPTV Kardeşim','tv':'TV Kardeşim Launcher'}

def require(ok,msg):
    if not ok: raise SystemExit(msg)

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def inspect(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<100*1024**2,'Dosya yok, bağlantı veya GitHub sınırından büyük')
    sig=subprocess.check_output(['apksigner','verify','--print-certs',str(path)],text=True)
    keys=re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([a-fA-F0-9]{64})$',sig,re.M)
    require(len(keys)==1,'Tek imzalayan bekleniyor')
    line=subprocess.check_output(['aapt2','dump','badging',str(path)],text=True).splitlines()[0]
    m=re.match(r"package: name='([A-Za-z][\w]*(?:\.[A-Za-z][\w]*)+)' versionCode='(\d+)' versionName='([^']+)'",line,re.ASCII)
    require(m and 0<int(m[2])<=2100000000,'Paket adı veya sürüm geçersiz')
    return dict(package=m[1],code=int(m[2]),version=m[3],signer=keys[0].lower(),sha256=sha(path))

def register(args):
    catalog=json.loads(CAT.read_text())
    x=inspect(args.apk.resolve())
    slot=args.slot
    app=catalog.get(slot)
    if not app:
        require(args.package==x['package'] and args.signer and args.signer.lower()==x['signer'],
                'İlk kayıtta bağımsız doğrulanan --package ve --signer zorunlu')
        require(args.summary and args.description and args.icon,'--icon, --summary ve --description zorunlu')
        require(all(a['package']!=x['package'] for a in catalog.values()),'Paket başka uygulamaya kayıtlı')
        from PIL import Image
        with Image.open(args.icon) as im:
            require(im.format=='PNG' and im.width==im.height,'Kare PNG gerekli')
            im.verify()
        app=catalog[slot]=dict(name=SLOTS[slot],package=x['package'],signer=x['signer'],
            summary=args.summary,description=args.description,category='Multimedia' if slot=='iptv' else 'System',releases={})
        loc=ROOT/'apps'/slot
        (loc/'screenshots').mkdir(exist_ok=True,parents=True)
        shutil.copyfile(args.icon,loc/'icon.png')
    require(x['signer']==app['signer'] and x['package']==app['package'],'APK imzası ya da paket adı farklı')
    require(x['code']>max(map(int,app['releases']),default=0),'versionCode artmalı')
    dst=APKS/f"{x['package']}_{x['code']}.apk"
    require(not dst.exists(),'Sürüm dosyası zaten var')
    shutil.copyfile(args.apk,dst)
    require(sha(dst)==x['sha256'],'Kopyalama hatası')
    app['releases'][str(x['code'])]=x['sha256']
    CAT.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
    print(dst.name,x['version'],x['sha256'])

def prepare(args):
    from PIL import Image
    import yaml
    work=args.work.resolve()
    url=args.base.rstrip('/')
    u=urlsplit(url)
    require((u.scheme=='https' or (u.scheme=='http' and u.hostname=='127.0.0.1')) and u.hostname and
            not(u.username or u.password or u.query or u.fragment) and re.fullmatch(r'[A-Za-z0-9._~:/%-]+',url),'Geçersiz Pages adresi')
    require(not work.exists(),'Yeni çalışma klasörü gerekli')
    repo=work/'repo'
    repo.mkdir(parents=True)
    meta=work/'metadata'
    meta.mkdir()
    cert=args.cert.read_bytes()
    config=dict(repo_url=url+'/fdroid/repo',repo_name='Kardeşim Apps',repo_icon='icon.png',
        repo_description='Kardeşim uygulamalarının Türkçe Android deposu.',archive_older=0,
        repo_pubkey=cert.hex(),repo_keyalias='repo',repo_maxage=86400)
    shutil.copyfile(ROOT/'web/logo.png',work/'icon.png')
    (work/'config.yml').write_text(yaml.safe_dump(config,allow_unicode=True))
    catalog=json.loads(CAT.read_text())
    expected=set()
    for slot,a in catalog.items():
        require(slot in SLOTS and a['name']==SLOTS[slot] and a['releases'],'Katalog kaydı geçersiz')
        pkg=a['package']
        folder=ROOT/'apps'/slot
        releases=[]
        for code,digest in a['releases'].items():
            name=f'{pkg}_{code}.apk'
            require(Path(name).name==name and name not in expected,'Geçersiz veya tekrarlanan APK')
            expected.add(name)
            path=APKS/name
            require(sha(path)==digest,'SHA-256 farklı: '+name)
            x=inspect(path)
            require(pkg==x['package'] and str(x['code'])==code and a['signer']==x['signer'],'Paket, imza veya sürüm farklı: '+name)
            shutil.copyfile(path,repo/name)
            releases.append(dict(x,file=name,size=path.stat().st_size))
        releases.sort(key=lambda x:x['code'],reverse=True)
        a['builds']=releases
        data=dict(Name=a['name'],Summary=a['summary'],Description=a['description'],
            Categories=[a['category']],License='Unknown',CurrentVersion=releases[0]['version'],
            CurrentVersionCode=releases[0]['code'],AllowedAPKSigningKeys=[a['signer']])
        (meta/(pkg+'.yml')).write_text(yaml.safe_dump(data,allow_unicode=True))
        loc=meta/pkg/'tr'
        loc.mkdir(parents=True)
        for k in ('name','summary','description'):
            (loc/(k+'.txt')).write_text(a[k])
        shutil.copyfile(folder/'icon.png',loc/'icon.png')
        shots=sorted((folder/'screenshots').glob('*'))
        a['shots']=[]
        for i,shot in enumerate(shots):
            if shot.name.startswith('.'):continue
            require(shot.suffix.lower() in ['.png','.jpg','.jpeg'] and not shot.is_symlink(),'Geçersiz resim')
            dst=loc/'phoneScreenshots'
            dst.mkdir(exist_ok=True)
            filename=f'{i+1:02}.png'
            with Image.open(shot) as im:im.convert('RGB').save(dst/filename)
            a['shots'].append(filename)
    require(expected and expected=={p.name for p in APKS.glob('*.apk')},'Kayıtsız APK var. tools/repo.py add kullanın.')
    (work/'verified.json').write_text(json.dumps(catalog,ensure_ascii=False))
    subprocess.run(['fdroid','update','--nosign','--pretty','--use-date-from-apk'],cwd=work,check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    commands=p.add_subparsers(dest='cmd',required=True)
    a=commands.add_parser('add')
    a.add_argument('slot',choices=SLOTS)
    a.add_argument('apk',type=Path)
    a.add_argument('--icon',type=Path)
    for key in ('package','signer','description','summary'):a.add_argument('--'+key)
    a=commands.add_parser('prepare')
    a.add_argument('--cert',type=Path,required=True)
    a.add_argument('--work',type=Path,required=True)
    a.add_argument('--base',required=True)
    args=p.parse_args()
    if args.cmd=='add':register(args)
    else:prepare(args)
