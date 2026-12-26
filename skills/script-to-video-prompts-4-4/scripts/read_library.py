"""Read only requested sections of one bundled library; standard library only."""
from pathlib import Path
import argparse,re,sys

ROOT=Path(__file__).resolve().parents[1]
HEADER=re.compile(r'^(?:(?P<section>\d{2}) (?P<section_title>.+)|(?P<entry>[A-Z]\d{2}|S-[A-Z]\d+) (?P<entry_title>.+))$')

def parse(text):
    lines=text.splitlines()
    found=[]
    for i,line in enumerate(lines):
        match=HEADER.match(line)
        if match: found.append((i,match))
    blocks={}
    for j,(start,match) in enumerate(found):
        end=found[j+1][0] if j+1<len(found) else len(lines)
        key=match['entry'] or 'section:'+match['section']
        if key in blocks: raise ValueError('Duplicate library identifier: '+key)
        blocks[key]='\n'.join(lines[start:end]).strip()
    intro='\n'.join(lines[:found[0][0]]).strip() if found else text.strip()
    return intro,blocks

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('library',choices=['effects','combat'])
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--guide',action='store_true')
    mode.add_argument('--ids',nargs='+',metavar='ID')
    mode.add_argument('--sources',nargs='+',metavar='SOURCE_ID')
    args=parser.parse_args(argv)
    source=ROOT/'references'/(args.library+'-library.md')
    intro,blocks=parse(source.read_text(encoding='utf-8'))
    if args.guide:
        keys=['section:'+n for n in (['00','01','16'] if args.library=='effects' else ['01','02','03','04','08','10'])]
        result=[intro]+[blocks[k] for k in keys]
    else:
        keys=list(dict.fromkeys(args.ids or args.sources))
        allowed=(r'(?:S-[A-Z]\d+|U\d{2})' if args.sources else (r'[PGFLDENOMCTYWQ]\d{2}' if args.library=='effects' else r'[BC]\d{2}'))
        bad=[k for k in keys if re.fullmatch(allowed,k) is None or k not in blocks]
        if bad: parser.error('Unknown or wrong-kind identifier(s): '+', '.join(bad))
        result=[blocks[k] for k in keys]
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    print('\n\n'.join(result))
    return 0

if __name__=='__main__':
    try: raise SystemExit(main())
    except (OSError,ValueError,KeyError) as exc:
        print('Unable to read the requested library: '+str(exc),file=sys.stderr)
        raise SystemExit(2)
