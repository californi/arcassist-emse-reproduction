"""Identify explicit adjacent source locators in a completed natural-language answer."""
import re
from collections import defaultdict
from pathlib import PurePosixPath

def examine(text, anchors):
    # Ignore inline-code/bold delimiters without joining lines or changing punctuation.
    clean=text.replace('`','').replace('**','')
    spans=defaultdict(set)
    for path in sorted({a['path'] for a in anchors}):
        base=PurePosixPath(path).name
        # Case-sensitive basename, followed by a colon, GitHub fragment, L label or 'lines'.
        head=r'(?<![\w.-])'+re.escape(base)+(r'(?:\.selected-lines\.json)?' if any(a.get('selected_envelope') for a in anchors if a['path']==path) else '')
        sep=r'(?:[ \t]*[:#][ \t]*(?:[Ll](?:ines?\.?[ \t]*)?)?|[ \t]*[,(]?[ \t]*(?:[Ll]ines?\.?[ \t]+|L(?=\d))|[ \t]*\([ \t]*)'
        nums=r'([0-9]+)(?:[ \t]*[-–—][ \t]*L?([0-9]+))?(?!\w)(?!\.\d)(?![ \t]*[-–—][ \t]*L?\d)'
        for match in re.finditer(head+sep+nums,clean):
            first=int(match[1]);last=int(match[2] or first)
            if 1<=first<=last:spans[path].add((first,last))
    rows=[]
    for a in anchors:
        first,last=a['lines']; cited=spans[a['path']]
        rows.append({'record':a['record'],'inside':any(first<=x<=y<=last for x,y in cited),
                     'exact':(first,last) in cited})
    return dict(records=rows,locators={p:[list(v) for v in sorted(xs)] for p,xs in sorted(spans.items()) if xs})

if __name__=='__main__':
    a=[{'path':'p/Example.kt','lines':[12,18],'record':'P01'}]
    def probe(t):return examine(t,a)['records'][0]
    for t in ('Example.kt:12-18','p/Example.kt#L12-L18','`Example.kt` (lines 12–18)','Example.kt, lines 12–18','Example.kt:12-18.'):
        assert probe(t)['exact'],t
    assert probe('Example.kt:15')['inside']
    for t in ('FakeExample.kt:12-18','Example.kt:3-90','Example.kt\nelsewhere lines 12–18','Example.kt:18-12'):
        assert not probe(t)['inside'],t
