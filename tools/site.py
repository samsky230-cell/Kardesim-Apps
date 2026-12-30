#!/usr/bin/env python3
"""Verify each signed index and export only public files."""
import json,re,shutil,subprocess,sys,zipfile
from html import escape as esc
from pathlib import Path
from string import Template
import yaml
from repo import ROOT,sha,require

def verify(repo,fp,apps,address):
    for jar,content in [('entry.jar','entry.json'),('index-v1.jar','index-v1.json'),('index.jar','index.xml')]:
        result=subprocess.check_output(['apksigner','verify','--min-sdk-version','23',
                '--max-sdk-version','23','--print-certs',str(repo/jar)],text=True)
        certs=re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})$',result,re.M)
        require(len(certs)==1 and certs[0].upper()==fp,'İndeks imzası farklı: '+jar)
        with zipfile.ZipFile(repo/jar) as z:
            require(z.read(content)==(repo/content).read_bytes(),'İmzalı içerik farklı: '+content)
    index=repo/'index-v2.json'
    entry=json.loads((repo/'entry.json').read_text())['index']
    require(entry['name']=='/index-v2.json' and sha(index)==entry['sha256'] and
            index.stat().st_size==entry['size'],'İmzalı SHA-256 kontrolü başarısız')
    v2=json.loads(index.read_text())
    require(v2['repo']['address']==address,'İndeks URL farklı')
    require(set(v2['packages'])=={a['package'] for a in apps.values()},'Eksik veya fazladan paket')
    files=set()
    for app in apps.values():
        pkg=v2['packages'][app['package']]
        require(set(pkg['versions'])==set(app['releases'].values()),'Sürüm kümesi farklı')
        for b in app['builds']:
            item=pkg['versions'][b['sha256']]
            obj=item['file']
            require(obj['name']=='/'+b['file'] and obj['sha256']==b['sha256']==sha(repo/b['file'])
               and item['manifest']['versionCode']==b['code']
               and item['manifest']['signer']['sha256']==[b['signer']], 'APK özeti veya imza hatası')
            files.add(b['file'])
        if app['shots']:
            shots=pkg['metadata']['screenshots']['phone']['tr']
            require(len(shots)==len(app['shots']),'Ekran görüntüsü sayısı farklı')
    require(files=={x.name for x in repo.glob('*.apk')},'Paket listesi farklı')
    def check_refs(x):
        if isinstance(x,list):
            for child in x:check_refs(child)
        if isinstance(x,dict):
            if 'sha256' in x and 'name' in x and 'size' in x:
                path=(repo/x['name'].lstrip('/')).resolve()
                require(path.is_relative_to(repo) and sha(path)==x['sha256'],'İndeks dosyası hatalı')
            for child in x.values():check_refs(child)
    check_refs(v2)

def card(slot,app,work,site):
    build=app['builds'][0]
    pkg=app['package']
    folder=site/'apps'/slot
    folder.mkdir(parents=True)
    shutil.copyfile(ROOT/'apps'/slot/'icon.png',folder/'icon.png')
    gallery=''
    for i,fn in enumerate(app['shots']):
        shutil.copyfile(work/'metadata'/pkg/'tr/phoneScreenshots'/fn,folder/fn)
        gallery+=f'<a href="apps/{slot}/{fn}"><img loading="lazy" alt="{esc(app["name"])} ekran görüntüsü {i+1}" src="apps/{slot}/{fn}"></a>'
    gallery=f'<div class="shots">{gallery}</div>' if gallery else ''
    history=''.join(f'<p><a download href="fdroid/repo/{b["file"]}">{esc(b["version"])} · {b["code"]}</a></p><code>{b["sha256"]}</code>' for b in app['builds'][1:])
    size=build['size']
    formatted=(f'{size/1048576:.1f} MB' if size>=1048576 else f'{size/1024:.1f} KB').replace('.',',')
    return f'''<article>
    <div class="identity"><img width="64" height="64" src="apps/{slot}/icon.png" alt="">
    <div><h3>{esc(app['name'])}</h3><span class="version">Sürüm {esc(build['version'])}</span></div></div>
    <p>{esc(app['description'])}</p>{gallery}
    <div class="actions"><a class="button" download href="fdroid/repo/{build['file']}">APK indir ↓</a><span>{formatted}</span></div>
    <details><summary>İmza ve sürüm bilgileri</summary>
    <p>{esc(pkg)} · {build['code']}</p><label>APK · SHA-256</label><code>{build['sha256']}</code>
    <label>UYGULAMA SERTİFİKASI · SHA-256</label><code>{build['signer']}</code>{history}</details>
    </article>'''

def export(work,out,cert):
    cfg=yaml.safe_load((work/'config.yml').read_text())
    fp=sha(cert).upper()
    apps=json.loads((work/'verified.json').read_text())
    repo=work/'repo'
    address=cfg['repo_url']
    verify(repo,fp,apps,address)
    require(not out.exists(),'Boş, yeni çıktı yolu verin')
    url=address+'?fingerprint='+fp
    out.mkdir(parents=True)
    public=out/'fdroid/repo'
    for path in repo.rglob('*'):
        rel=path.relative_to(repo)
        if rel.parts[0]=='status' or path.name=='index_unsigned.jar' or path.suffix=='.idsig':continue
        require(not path.is_symlink(),'Sembolik bağlantı reddedildi')
        if path.is_file():
            dst=public/rel
            dst.parent.mkdir(exist_ok=True,parents=True)
            with path.open('rb') as src,dst.open('wb') as dest:shutil.copyfileobj(src,dest)
    shutil.copyfile(cert,out/'repo.der')
    for f in ['logo.svg','site.css']:shutil.copyfile(ROOT/'web'/f,out/f)
    shutil.copyfile(repo/'index.png',out/'repo-qr.png')
    (out/'repo-url.txt').write_text(url+'\n')
    notice='<p class="notice">Yerel önizleme • Bu adres ve test anahtarı yalnızca bu cihazdaki deneme sunucusu içindir.</p>' if address.startswith('http:') else ''
    cards=''.join(card(k,a,work,out) for k,a in apps.items())
    page=Template((ROOT/'web/index.html').read_text()).substitute(url=esc(url),add=esc('https://fdroid.link/#'+url),
        notice=notice,cards=cards,count=len(apps),fingerprint=fp)
    (out/'index.html').write_text(page)
    sums=[]
    for f in sorted(out.rglob('*')):
        if f.is_file():
            require(f.suffix.lower() in ['.html','.png','.jpg','.jpeg','.svg','.css','.json','.apk','.jar','.xml','.txt','.der','.webp','.gz','.asc'],'Beklenmeyen çıktı: '+f.name)
            sums.append(f'{sha(f)}  {f.relative_to(out)}\n')
    (out/'SHA256SUMS').write_text(''.join(sums))
    print(url)
    print('Doğrulandı:',len(apps),'uygulama,',len(sums),'dosya')

if __name__=='__main__':export(*(Path(p).resolve() for p in sys.argv[1:]))
