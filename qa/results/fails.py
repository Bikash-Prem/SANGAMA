import re,sys
t=open(sys.argv[1],encoding='utf-8',errors='replace').read()
blocks=re.split(r'\n  (?=\d+\) \[chromium\])',t)
for b in blocks[1:]:
    lines=[l for l in b.split('\n') if l.strip() and not l.strip().startswith(('+ ','- ','at ','attachment','Error Context','Call log'))]
    print('\n'.join(l[:int(sys.argv[2])] for l in lines[:int(sys.argv[3])]))
    print('=========')
