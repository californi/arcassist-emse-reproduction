"""Derive M5/M6 margins for the three matched contrasts from case aggregates."""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'


def read(name):
    with (DATA / name).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    inputs = {(r['case'], r['condition']): r for r in read('case-item-counts.csv')}
    pairs = read('paired-evidence-directions.csv')
    with (DATA / 'gqm-item-summary.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['metric', 'first_condition', 'second_condition', 'applicable_cases',
                         'applicable_items', 'first_matches', 'second_matches'])
        for metric in ('M5', 'M6'):
            for a, b in (('C0', 'C1-T'), ('C1-T', 'C1-V'), ('C0', 'C2')):
                cases = [r['case'] for r in pairs if (r['first'], r['second']) == (a, b)
                         and int(r['pairs']) and r[metric] != 'not applicable']
                if len(cases) != len(set(cases)):
                    raise ValueError('Duplicate case in a contrast')
                def total(arm, suffix):
                    return sum(int(inputs[c, arm][metric + suffix]) for c in cases)
                if total(a, '_items') != total(b, '_items'):
                    raise ValueError('Mismatched denominators')
                writer.writerow([metric, a, b, len(cases), total(a, '_items'),
                                 total(a, '_matched'), total(b, '_matched')])


if __name__ == '__main__':
    main()
