import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build import ROOT, build
from refresh import COLUMNS, parse_sheet, discover, clean_url

class ProgramTests(unittest.TestCase):
    def test_saved_pages_and_additional_topic(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            shutil.copytree(ROOT/'web', root/'web')
            for name in ('tool.json', 'config.json'):
                shutil.copyfile(ROOT/name,root/name)
            config=json.loads((root/'config.json').read_text())
            config['topics'].append(dict(config['topics'][0],slug='tax-credits',term='tax credit',title='Tax credits'))
            (root/'config.json').write_text(json.dumps(config))
            build(root)
            site=root/'dist'
            self.assertTrue((site/'results/tax-credits/index.html').is_file())
            parent = (site/'index.html').read_text()
            self.assertIn('data-coolcode-commitments',parent)
            self.assertIn('Buy equipment',parent)
            self.assertIn('Include matches in full program descriptions',parent)
            self.assertIn('Full program description',(site/'results/apprenticeship-support/index.html').read_text())
            urls = [n.text for n in ET.parse(site/'sitemap.xml').getroot().iter() if n.tag.endswith('}loc')]
            for url in urls:
                path=site/url.split('/programshelf/')[1]/'index.html'
                self.assertIn(f'rel="canonical" href="{url}"',path.read_text())
            example=(site/'results/export-programs/index.html').read_text()
            self.assertIn('CanExport', example)
            self.assertIn('Counts by inventory edition', example)

    def test_reordered_columns_unicode_and_bad_provider(self):
        fields=[f'{f} - {l}' for l in ('French','English') for f in COLUMNS]
        data=['Titre','Bref','Texte','Équipe',None,'Title','Short','Text','Team','https://example.ca']
        with self.assertRaisesRegex(ValueError, 'ambiguous program column'):
            parse_sheet([fields+['Title  - English'],data+['Conflicting title']])
        row=parse_sheet([fields,data])[0]
        self.assertEqual(row['fr']['org'],'Équipe')
        self.assertEqual(row['en']['url'],'https://example.ca')
        self.assertEqual(clean_url('/'),'')
        with self.assertRaises(ValueError):clean_url('javascript:alert(1)')

    def test_neweditions_and_licence(self):
        package={'license_id':'ca-ogl-lgo','resources':[{'name':f'IC Programs and Services ({name})','url':f'https://open.canada.ca/{i}.xlsx'} for i,name in enumerate(('2023 November','2025 July','2027 May'))]}
        self.assertEqual(sorted(discover(package,'2025-01')),['2025-07','2027-05'])
        with self.assertRaises(ValueError):discover(dict(package,license_id='changed'),'2025-01')
