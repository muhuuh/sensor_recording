"""Repository contracts: runnable offline, including in a clone without recordings."""
import csv
import json
import re
import subprocess
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'!?\[[^\]\n]*\]\((<[^>]+>|[^\s)]+)\)')
ESSENTIAL = ('AGENTS.md', 'MEMORY.md', 'README.md', 'docs/README.md',
             'docs/descriptions/sensor_rig_restart_guide.md', 'docs/evidence/README.md',
             'docs/sessions.csv', 'plans/README.md', 'studies/README.md')


def markdown_files():
    return sorted([*ROOT.glob('*.md'), *(ROOT/'docs').rglob('*.md'),
                   *(ROOT/'plans').rglob('*.md'), *(ROOT/'studies').rglob('*.md')])


def visible_markdown(path):
    return re.sub(r'^```[^\n]*\n.*?^```\s*$', '', path.read_text(encoding='utf-8'),
                  flags=re.M | re.S)


def anchors(path):
    used = {}
    result = set()
    for heading in re.findall(r'^#{1,6}\s+(.+?)\s*#*$', visible_markdown(path), re.M):
        heading = re.sub(r'\[([^]]+)\]\([^)]*\)', r'\1', heading)
        slug = re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-')
        count = used.get(slug, 0)
        used[slug] = count + 1
        result.add(slug if not count else f'{slug}-{count}')
    return result


def local_links(path):
    for match in LINK.finditer(visible_markdown(path)):
        url = match[1].strip('<>')
        if re.match(r'^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)', url):
            continue  # External URLs and documented machine-specific personal skills.
        name, _, fragment = unquote(url).partition('#')
        target = (path.parent/name).resolve() if name else path
        yield url, target, fragment


class RepositoryStructure(unittest.TestCase):
    def test_essential_documents_exist(self):
        for name in ESSENTIAL:
            with self.subTest(file=name):
                path = ROOT/name
                self.assertTrue(path.is_file(), f'Essential document missing: {name}')
                self.assertTrue(path.read_text(encoding='utf-8').strip())

    def test_all_local_markdown_links_and_anchors_resolve(self):
        errors = []
        for path in markdown_files():
            if path.name in ('backlog_template.md', 'agent_scratchpad_template.md'):
                continue  # Deliberate topic placeholders in blank templates.
            for url, target, fragment in local_links(path):
                if not target.is_relative_to(ROOT):
                    errors.append(f'{path.relative_to(ROOT)}: link outside repository: {url}')
                elif not target.exists():
                    errors.append(f'{path.relative_to(ROOT)}: missing {url}')
                elif fragment and target.suffix == '.md' and fragment not in anchors(target):
                    errors.append(f'{path.relative_to(ROOT)}: missing anchor {url}')
        self.assertEqual(errors, [], '\n'.join(errors))

    def test_markdown_is_reachable_from_repository_readme(self):
        reached, pending = set(), [ROOT/'README.md']
        while pending:
            path = pending.pop()
            if path in reached or not path.is_file():
                continue
            reached.add(path)
            if path.name in ('backlog_template.md', 'agent_scratchpad_template.md'):
                continue
            pending.extend(t for _, t, _ in local_links(path) if t.suffix == '.md' and t.is_relative_to(ROOT))
        self.assertEqual(set(markdown_files())-reached, set(), 'Document has no route from README')

    def test_directory_categories_and_evidence_packages_are_registered(self):
        allowed = {'.git', '.venv', '.codex', '.agents', '.pytest_cache', '__pycache__',
                   'docs', 'plans', 'rasp_pi', 'scripts', 'tests', 'raw_logs', 'output', 'studies'}
        self.assertEqual({p.name for p in ROOT.iterdir() if p.is_dir()}-allowed, set())
        self.assertEqual({p.name for p in (ROOT/'docs').iterdir() if p.is_dir()},
                         {'descriptions', 'evidence', 'scratchpads'})
        evidence = ROOT/'docs/evidence'
        self.assertEqual({p.name for p in evidence.iterdir() if p.is_dir()}, {'rig-readiness', 'microphone'})
        indexed = {t for _, t, _ in local_links(evidence/'README.md')}
        for topic in evidence.iterdir():
            if topic.is_dir():
                for package in topic.iterdir():
                    self.assertTrue(package.is_dir(), 'Put evidence files in a registered package')
                    self.assertTrue(package in indexed or any(package in t.parents for t in indexed),
                                    f'Unindexed package: {package}')
        out = ROOT/'output'
        if out.exists():
            self.assertEqual({p.name for p in out.iterdir() if p.is_dir()}-{'operations','studies','tmp'}, set())
            operations = out/'operations'
            if operations.exists():
                self.assertEqual({p.name for p in operations.iterdir() if p.is_dir()}-
                                 {'preparation','control','diagnostics'}, set())
            temporary = out/'tmp'
            if temporary.exists():
                retention = json.loads((temporary/'retention.json').read_text())
                registry = retention['folders']
                self.assertEqual({p.name for p in temporary.iterdir() if p.is_dir()}-set(registry), set())
                self.assertEqual({p.name for p in temporary.iterdir() if p.is_file()}-
                                 {'retention.json'}-set(retention.get('files',{})), set(),
                                 'Unregistered loose temporary files must be retired or given a retention reason')

    def test_every_maintained_file_has_an_index_or_document_reference(self):
        indexed = {target for doc in markdown_files() for _, target, _ in local_links(doc)}
        files = [*ROOT.glob('*')]
        for name in ('scripts','rasp_pi','tests','docs','plans','studies'):
            files.extend((ROOT/name).rglob('*'))
        unowned = [str(p.relative_to(ROOT)) for p in files if p.is_file()
                   and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')
                   and p != ROOT/'README.md' and p not in indexed]
        self.assertEqual(unowned, [], 'Unreferenced maintained files: '+str(unowned))

    def test_operational_outputs_have_a_defined_shape(self):
        expected = {
            'preparation': {'preparation.json','validation.json','terminal_ready.json'},
            'control': {'capture_validation.json','validation_on_pi.json','transfer_verification.json',
                        'pi_sha256_manifest.json','controller_result.json','thermal_review.png',
                        'mic_listen_normalized.wav','rode_listen_16bit.wav'},
            'diagnostics': {'report.json','preview_verification.json','rode_listen_16bit.wav',
                            'rode_listen_16bit.wav.partial','context.json'},
        }
        for kind, names in expected.items():
            base = ROOT/'output/operations'/kind
            if not base.exists():
                continue
            for run in base.iterdir():
                if kind == 'preparation' and run.name == 'prepare.lock':
                    continue
                self.assertTrue(run.is_dir(), f'Loose operational file: {run}')
                for artifact in run.iterdir():
                    self.assertTrue(artifact.is_file() and artifact.name in names,
                                    f'Unplanned operational artifact: {artifact}')

    def test_study_runs_are_registered_and_do_not_keep_redundant_outputs(self):
        base = ROOT/'output/studies'
        if not base.exists():
            return
        for study in base.iterdir():
            self.assertTrue((ROOT/'studies'/study.name/'study.json').is_file())
            for run in study.iterdir():
                self.assertTrue((run/'run.json').is_file(), f'Run without provenance: {run}')
                self.assertFalse((run/'matplotlib_cache').exists())
                if study.name == 'robot-baseline':
                    for name in ('sensor_statistics.csv','thermal_diagnostic.png'):
                        self.assertFalse((run/name).exists())
                    self.assertFalse(list(run.glob('session_*/validation.log')))

    def test_session_catalog_and_study_lineage(self):
        with (ROOT/'docs/sessions.csv').open(newline='', encoding='utf-8') as f:
            sessions = list(csv.DictReader(f))
        ids = [row['session_id'] for row in sessions]
        self.assertEqual(len(ids), len(set(ids)), 'Duplicate session catalog identity')
        for row in sessions:
            self.assertRegex(row['session_id'], r'^session_\d{8}_\d{6}$')
            self.assertEqual(row['raw_path'], 'raw_logs/pi_sessions/'+row['session_id'])
            for key in ('reference_report','input_manifest'):
                target = (ROOT/row[key]).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.is_file())
            manifest = json.loads((ROOT/row['input_manifest']).read_text())
            self.assertIn(row['session_id'], manifest['sessions'])
            scope = row['archive_scope']
            self.assertIn(scope, ('complete', 'non_vision_subset'))
            archived = manifest['sessions'][row['session_id']]
            self.assertEqual(scope, archived.get('archive_scope', 'complete'))
            if scope == 'non_vision_subset':
                self.assertIn('omitted', row['imaging_scope'].lower())
                self.assertGreater(archived['omitted_files'], 0)
                self.assertTrue(archived['files'])
                self.assertFalse(any(p.startswith('camera_frames/') or p == 'mlx90640.npz'
                                     for p in archived['files']))
            for study_id in row['study_ids'].split(';'):
                self.assertTrue((ROOT/'studies'/study_id/'study.json').is_file())
        index_targets = {t for _, t, _ in local_links(ROOT/'studies/README.md')}
        for study in (ROOT/'studies').iterdir():
            if not study.is_dir():
                continue
            self.assertIn(study/'README.md', index_targets)
            config = json.loads((study/'study.json').read_text())
            self.assertEqual(config['study_id'], study.name)
            self.assertTrue(set(config['sessions']) <= set(ids))
            self.assertTrue((study/config['current_result']).is_file())
            self.assertTrue((study/config['input_manifest']).is_file())

    def test_observed_events_have_catalogued_sources_and_explicit_time_basis(self):
        with (ROOT/'docs/sessions.csv').open(newline='', encoding='utf-8') as f:
            session_ids = {r['session_id'] for r in csv.DictReader(f)}
        with (ROOT/'docs/session_events.csv').open(newline='', encoding='utf-8') as f:
            events = list(csv.DictReader(f))
        self.assertTrue(events)
        for row in events:
            self.assertIn(row['session_id'], session_ids)
            for key in ('event', 'source', 'confidence', 'time_basis'):
                self.assertTrue(row[key].strip(), f'Missing {key}: {row}')
            self.assertEqual(bool(row['start_s']), bool(row['end_s']),
                             'Use both interval bounds or leave both unknown')
            if row['start_s']:
                start, end = float(row['start_s']), float(row['end_s'])
                self.assertGreaterEqual(start, 0)
                self.assertGreaterEqual(end, start)
            if row['event'].endswith('_onset_estimate'):
                self.assertIn('uncertainty', row['time_basis'].lower())

    def test_raw_output_and_environment_stay_out_of_git(self):
        tracked = subprocess.check_output(['git','ls-files','--','raw_logs','output','.venv'], cwd=ROOT)
        self.assertEqual(tracked.strip(), b'')
        probes = [b'raw_logs/pi_sessions/session_20990101_000000/bme680.csv',
                  b'output/operations/control/probe/report.json',
                  b'output/studies/robot-baseline/probe/run.json',
                  b'output/tmp/probe.txt', b'.venv/Lib/site-packages/probe.py']
        result = subprocess.run(['git','check-ignore','-z','--stdin'], input=b'\0'.join(probes)+b'\0',
                                cwd=ROOT, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(result.stdout.rstrip(b'\0').split(b'\0')), set(probes))


if __name__ == '__main__':
    unittest.main()
