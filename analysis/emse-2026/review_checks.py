"""Descriptive checks for the article and the supplementary appendix.
Run with Python 3.10+ from the checkout. An optional argument selects a repository root.
All inputs are read-only. No model execution or external dependencies.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import csv
import json
import re
import sys

if not __debug__:
    sys.exit('Run without -O so that all verification checks are active.')
if len(sys.argv) > 2:
    sys.exit('Usage: python3 review_checks.py [REPOSITORY_ROOT]')
root = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path(__file__).resolve().parents[2]
res = root / 'analysis/emse-2026/results'
def read(p):
    with p.open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))

judgments = read(res / 'judgments.csv')
cases = sorted({j['answer'].split('-')[0] for j in judgments})
answers = {r['answer']: r for r in read(res / 'answer_measures.csv')}
packages = root/'docs/coauthor-review'
refs = {}
for path in sorted((packages/'03_Evaluation_References').glob('CASE*.json')):
    for item in json.loads(path.read_text(encoding='utf-8'))['items']:
        refs[item['id']] = item
assert (len(judgments), len(cases), len(answers), len(refs)) == (221,8,29,63)
slots = read(root / 'positions.csv')
complete = {}
for r in slots:
    if r['terminal_status']=='COMPLETE':
        key = r['case']+'-'+r['condition']
        counts = int(r['exact']),int(r['fidelity'])
        assert counts == complete.setdefault(key,counts)
assert set(complete)==set(answers)
print('Observed scores, one per distinct answer')
print('At least one exact citation (True or False), fidelity rating, count')
for key,n in sorted(Counter((x>0, f) for x,f in complete.values()).items()):
    print(*key,n)
rows = {}
for j in judgments:
    a=j['answer']
    r=refs[j['item']]
    assert (j['reference'],j['kind']) == (r['final_author_label_English'],r['kind_English'])
    q=json.loads((root/j['assessment_path']).read_text(encoding='utf-8'))
    t=next(k for k in q['item_judgments'] if k['item_id']==j['item'])
    assert j['stance']==t['stance'].lower()
    assert (j['outcome']=='match') == (j['stance']==j['reference'])
    rows.setdefault(a,{})[j['item']]=j
for a,rr in rows.items():
    assert F(sum(j['outcome']=='match' for j in rr.values()),len(rr)) == F(answers[a]['overall_item_agreement'])
    assert complete[a][1]==int(answers[a]['fidelity'])

def paired(keep=lambda r: True, state=(1,1)):
    for c in cases:
        aid,bid=c+'-C0',c+'-C1-T'
        left,right=rows[aid],rows[bid]
        assert set(left)==set(right)
        cells=[]
        for k,j in left.items():
            if not keep(j):
                continue
            x,y=(int(v['outcome']=='match') for v in (j,right[k]))
            if k=='EMSE-03-03':
                x,y=state
            cells.append((k,j['overlap_group'],x,y))
        if cells:
            yield c,cells,complete[aid][1],complete[bid][1]

def summary(pairs):
    changes=[]
    joint=Counter()
    gains=Counter()
    losses=0
    for case,items,fa,fb in pairs:
        change=F(sum(y-x for k,g,x,y in items),len(items))
        changes.append(change)
        if change>0:
            joint['up' if fb>fa else 'down' if fb<fa else 'same']+=1
        gains.update(g for k,g,x,y in items if y>x)
        losses+=sum(y<x for k,g,x,y in items)
    return 100*sum(changes)/len(changes),joint,gains,losses

print('\nTable 9. C0 to C1-T by supplied information')
print('Group, total, unmatched in C0, gained, gain percentage among unmatched, lost')
for group in 'DPI':
    cells=[(x,y) for c,items,fa,fb in paired() for k,g,x,y in items if g==group]
    available=sum(x==0 for x,y in cells)
    gains=sum(y>x for x,y in cells)
    print(group, len(cells),available,gains,round(100*gains/available,1),sum(y<x for x,y in cells))
print('\nTable 7. Cases, matches in C0, matches in C1-T, denominator, fidelity in C0 and C1-T')
for c,items,fa,fb in paired():
    print(c,sum(t[2] for t in items),sum(t[3] for t in items),len(items),fa,fb)

stat='static_conditional_hypothesis'
hyp=[j for j in judgments if j['kind']==stat]
print('\nFocal static conditional hypotheses by overlap and outcome')
print(len({j['item'] for j in hyp}),len(hyp),dict(Counter((j['overlap_group'],j['outcome']) for j in hyp)))
print('C0 outcomes for the 13 additional-inference items by kind')
print(dict(Counter((j['kind'],j['outcome']) for j in judgments if j['answer'].endswith('-C0') and j['overlap_group']=='I')))
print('All additional-inference items outside Railbench are static conditional hypotheses',
      all(j['kind']==stat for j in judgments if j['overlap_group']=='I' and not j['answer'].startswith('CASE13')))
print('\nReviewer sensitivity checks. The original analysis retains all focal items.')
for title,keep in [
    ('Original',lambda j:True),
    ('Excluding seven focal static conditional hypotheses',lambda j:j['kind']!=stat),
    ('Written expectations only',lambda j:j['kind']=='written_test_expectation')]:
    pp,joint,gains,losses=summary(paired(keep))
    print(title, 'mean change (pp)',round(float(pp),2),'fidelity among gainers',dict(joint),'gained by group',dict(gains),'lost',losses)
print('\nTurnex EMSE-03-03. Extending the published sensitivity check to RQ2')
print('C0, C1-T, scenarios, mean gain (pp), higher fidelity among item gainers, higher fidelity among written-expectation gainers, D gains among gains')
archive=read(res/'turnex_sensitivity.csv')
assert len(archive)==16
assert {tuple(int(s[c]) for c in ('C0','C1-T','C1-V','C2')) for s in archive} == set(product([0,1], repeat=4))
for state in product([0,1],repeat=2):
    pp,joint,gains,losses=summary(paired(state=state))
    _,written,_,_=summary(paired(lambda j:j['kind']=='written_test_expectation',state))
    sub=[s for s in archive if (int(s['C0']),int(s['C1-T']))==state]
    assert len(sub)==4 and all(abs(float(s['mean_change_pp'])-pp)<1e-7 for s in sub)
    print(*state,len(sub),round(float(pp),1),f"{joint['up']}/{sum(joint.values())}",f"{written['up']}/{sum(written.values())}",f"{gains['D']}/{sum(gains.values())}")
print('\nCounts reflect the recorded labels. No new human judgments or raw agreement statistic were generated.')

print('\nC2 evidence inventory. Each relationship references two fact IDs.')
print('Counts group relationships by the number of those IDs pointing to a path with line bounds.')
print('Case, fact records, path-and-line records, relationships, 0 / 1 / 2 path-and-line references')
def line_fact(r):
    return bool(r.get('path')) and bool(r.get('first_line')) and bool(r.get('last_line'))
sums=Counter()
for p in sorted((packages/'05_Supplementary_Evidence').glob('C2*/CASE*/ArcAssist-preparation.json')):
    d=json.loads(p.read_text(encoding='utf-8'))
    facts={i['fact_id']:line_fact(i) for i in d['cited_facts']}
    rel=d['candidate']['relations']
    assert all(len(set(r['fact_ids']))==len(r['fact_ids'])==2 for r in rel)
    group=Counter(sum(facts[k] for k in r['fact_ids']) for r in rel)
    sums.update(group)
    print(p.parent.name,len(facts),sum(facts.values()),len(rel),[group[n] for n in range(3)])
assert sum(sums.values()) == 24, 'Incomplete C2 relationship inventory'
print('Total',sum(sums.values()),'relationships', [sums[n] for n in range(3)])
print('These are metadata counts, not validation of a dependency.')

print('\nWritten expectation items. Group, total, matches under C0 and C1-T')
for group in 'DPI':
    cells=[(x,y) for c,items,fa,fb in paired(lambda j:j['kind']=='written_test_expectation') for k,g,x,y in items if g==group]
    print(group,len(cells),sum(x for x,y in cells),sum(y for x,y in cells))

print('\nC0 omission subset only. Group, omissions in C0, matches in C1-T')
for group in 'DPI':
    cells=[y for c,items,fa,fb in paired(lambda j:j['outcome']=='omitted') for k,g,x,y in items if g==group]
    print(group,len(cells),sum(cells))

reference_files=[json.loads(p.read_text(encoding='utf-8')) for p in (packages/'03_Evaluation_References').glob('CASE*.json')]
print('\nFile-level reference_approved_original flags',dict(Counter(d['reference_approved_original'] for d in reference_files)))
print('Item-level author_label_applies_to_original_PT flags',dict(Counter(r['human_confirmation']['author_label_applies_to_original_PT'] for r in refs.values())))
print('Item-level translation_author_approval flags',dict(Counter(r['human_confirmation']['translation_author_approval'] for r in refs.values())))


def excerpt(path, span):
    """Read one inclusive, one-based line interval in the local evidence archive."""
    match = re.fullmatch(r'(\d+)(?:-(\d+))?', span)
    assert match, f'Invalid line interval: {span}'
    first = int(match[1])
    last = int(match[2] or first)
    lines = path.read_text(encoding='utf-8').splitlines()
    assert 1 <= first <= last <= len(lines), f'Out of range: {path} {span}'
    return '\n'.join(lines[first - 1:last])


def check_assignment_evidence():
    """Check the Table 10 assignments and Appendix Q locators without network access."""
    sources = read(res / 'failure_sources.csv')
    evidence = read(res.parent / 'RQ3-evidence.csv')
    archive = {r['answer']: r for r in sources}
    assert len(archive) == len(sources) == 29 and set(archive) == set(answers)
    expected = Counter((r['answer'], code) for r in sources for code in r['codes'])
    actual = Counter((r['answer'], r['code']) for r in evidence)
    assert len(evidence) == len(actual) == 40 and expected == actual, 'RQ3 assignments differ'
    table = read(res / 'results-failures.csv')
    assert len(table) == len({r['code'] for r in table}) == 9
    counts = Counter((a.split('-', 1)[1], code) for a, code in actual)
    assert {code for _, code in counts} == {r['code'] for r in table}
    conditions = ('C0', 'C1-T', 'C1-V', 'C2')
    for row in table:
        code = row['code']
        assert all(counts[c, code] == int(row[c]) for c in conditions), code
        assert sum(counts[c, code] for c in conditions) == int(row['answers']), code

    case_root = packages / '02_Evidence_Packages' / 'Common_By_Repository'
    base_url = 'https://github.com/californi/arcassist-emse-reproduction/blob/main/'
    links = 0
    for row in evidence:
        answer = row['answer']
        key = (answer, row['code'])
        assert all(v and v.strip() for v in row.values()), f'Incomplete row: {key}'
        relative = archive[answer]['answer_path']
        interval = row['answer_lines']
        assert row['answer_url'] == base_url + relative + '#L' + interval.replace('-', '-L'), key
        passage = excerpt(root / relative, interval).replace('*', '').replace(chr(96), '')
        for part in row['original_wording_without_markdown'].split(' / '):
            quote = part.strip('“”')
            assert quote and quote in passage, f'Quotation differs: {key} {interval}'
        folder = case_root / Path(relative).parent.name
        brief = (folder / 'AUTHOR_BRIEF.md').read_text(encoding='utf-8')
        repo = re.search(r'^Repository: ([^#\s]+)', brief, re.M)[1]
        revision = re.search(r'^Declared BASE revision: .([0-9a-f]{40})', brief, re.M)[1]
        prefix = f'https://github.com/{repo}/blob/{revision}/'
        for url in row['source_urls'].split(' | '):
            assert url.startswith(prefix), f'Wrong repository or revision: {key}'
            name, lines = url.removeprefix(prefix).split('#L')
            assert not Path(name).is_absolute() and '..' not in Path(name).parts, key
            excerpt(folder / 'common' / name, lines.replace('-L', '-'))
            links += 1
    assert links == 43, 'Incomplete source links'
    print(f'\nRQ3. Verified {len(actual)} assignments across {len(archive)} answers and '
          f'{len(table)} categories, including {len(evidence)} answer passages and '
          f'{links} source intervals.')
    print('These checks verify the recorded codes, quotations and locations. '
          'The interpretation of each passage remains a human judgment.')


check_assignment_evidence()
