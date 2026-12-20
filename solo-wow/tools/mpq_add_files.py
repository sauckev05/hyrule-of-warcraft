#!/usr/bin/env python3
"""Copy an MPQ, adding (or replacing) files: every file the source's (listfile) names is kept.

    mpq_add_files.py <src.MPQ> <out.MPQ> <archive name>=<local file> [...]
e.g. mpq_add_files.py patch-Z.MPQ new.MPQ 'Interface\\Buttons\\ZeldaStaggerStars.m2=ZeldaStaggerStars.m2'
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpq

src, out = sys.argv[1], sys.argv[2]
a = mpq.Archive(src)
names = [l for l in a.read('(listfile)').decode('latin1').replace('\r', '').split('\n') if l]
files = {n: a.read(n) for n in names if n != '(listfile)'}
for arg in sys.argv[3:]:
    name, path = arg.split('=', 1)
    old = next((n for n in files if n.lower() == name.lower()), None)
    if old:
        del files[old]
    files[name] = open(path, 'rb').read()
mpq.write_archive(out, files)
print(out, len(files), 'files')
