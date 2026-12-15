"""Rebuild the public numerical results in a temporary, output-free directory."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
# The computation starts with these aggregate records. No private file is read.
INPUT = ['repository-packages', 'case-item-counts', 'item-overlap',
         'overlap-audit-counts', 'source-record-summary', 'c2-preparation-audit',
         'c2-citation-novelty']
OUTPUT = [*(f'table-{i}' for i in range(3, 8)), 'figure-counts', 'citation-sensitivity',
          'repository-contrasts', 'omission-sensitivity', 'c2-case-comparison',
          'paired-evidence-directions', 'shared-evidence-measures', 'gqm-item-summary',
          'discussion-summary']


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.reader(stream))


def rebuild(tmp):
    def run(file):
        return subprocess.run([sys.executable, '-E', '-s', '-B', '-X', 'utf8', file],
                              cwd=tmp, check=True, stdout=subprocess.PIPE).stdout

    for f in ('reproduce.py', 'positions.csv'):
        shutil.copyfile(ROOT / f, tmp / f)
    shutil.copytree(ROOT / 'plots', tmp / 'plots', ignore=shutil.ignore_patterns('__pycache__'))
    (tmp / 'data').mkdir()
    for name in INPUT:
        f = 'data/' + name + '.csv'
        shutil.copyfile(ROOT / f, tmp / f)
    actual = run('reproduce.py').replace(b'\r\n', b'\n')
    check(actual == (ROOT / 'expected.json').read_bytes().replace(b'\r\n', b'\n'),
          'The original numerical summaries differ from expected.json')
    stats = json.loads(actual)
    print('Positions:', stats['scheduled'], '  Completed:', stats['states']['COMPLETE'])
    print('Pairs:', {k: v['pairs'] for k, v in stats['paired'].items()})
    tasks = [('derive_tables', None), ('derive_figure_counts', None), ('derive_figure_data', None),
             ('compare_oracle_evidence', 'tables/shared-evidence-rows.tex'),
             ('derive_gqm', None), ('derive_c2_cases', 'tables/c2-case-comparison-rows.tex'),
             ('build_contrasts', 'figures/main/repository-contrast-profile.tex'),
             ('build_sensitivity', 'figures/main/sensitivity-results.tex'),
             ('build_discussion_summary', 'figures/main/discussion-results-map.tex')]
    for script, output in tasks:
        text = run(f'plots/{script}.py').decode('utf-8').replace('\r\n', '\n')
        if output:
            check(text == (ROOT / output).read_text(encoding='utf-8'), f'Different TeX: {output}')
    for name in OUTPUT:
        path = f'data/{name}.csv'
        check(read_csv(tmp / path) == read_csv(ROOT / path), f'Different values: {path}')
    print(f'Checked expected.json, {len(OUTPUT)} recomputed CSV tables and five LaTeX outputs.')
    print('This checks calculations from derived data. It does not re-score or regenerate answers.')


def main():
    check(sys.version_info >= (3, 10), 'Use Python 3.10 or later')
    for entry in (ROOT / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        digest, name = entry.split('  ', 1)
        check(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest,
              f'Checksum mismatch in {name}. Start from an unmodified archive.')
    with TemporaryDirectory(prefix='emse-') as directory:
        rebuild(Path(directory))


if __name__ == '__main__':
    main()
