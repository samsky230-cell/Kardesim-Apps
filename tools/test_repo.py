"""Uses the real APKs in the catalog. No dummy packages."""
import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import repo

class PackageRules(unittest.TestCase):
    def test_catalog(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for slot,app in json.loads(repo.CAT.read_text()).items():
                for code,digest in app['releases'].items():
                    apk=repo.APKS/f"{app['package']}_{code}.apk"
                    x=repo.inspect(apk)
                    self.assertEqual((app['package'],int(code),digest,app['signer']),
                                     (x['package'],x['code'],x['sha256'],x['signer']))
                    temp=root/'catalog.json'
                    args=SimpleNamespace(slot=slot,apk=apk)
                    with patch.object(repo,'CAT',temp),patch.object(repo,'APKS',root),patch.object(repo,'inspect',return_value=x):
                        temp.write_text(json.dumps({slot:dict(app,releases={})}))
                        repo.register(args)
                        self.assertEqual(repo.sha(root/apk.name),digest)
                        with self.assertRaisesRegex(SystemExit,'versionCode'):
                            repo.register(args)
                        temp.write_text(json.dumps({slot:dict(app,signer='0'*64)}))
                        with self.assertRaisesRegex(SystemExit,'imzası'):
                            repo.register(args)
    def test_key_not_tracked(self):
        for f in repo.ROOT.rglob('*'):
            if f.is_file() and not any(dir in f.parts for dir in ('.git','.venv','_work')):
                self.assertNotIn(f.suffix.lower(),{'.p12','.jks','.key','.pass','.keystore','.b64','.pem'})

if __name__=='__main__':unittest.main()
