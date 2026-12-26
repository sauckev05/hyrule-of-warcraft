#!/usr/bin/env python3
"""One armor type (user, 2026-12-25): the client's names for it. ItemSubClass.dbc's Mail (class 4, subclass 3) becomes
"Armor" (tooltips, the auction house, recipe lists), and in SkillLine.dbc the Mail skill becomes "Armor" and Cloth, which
only cloaks still need, "Cloaks". The two files come from the server's own data\\dbc; both results go into patch-Z.

    armor_type_names.py <folder with ItemSubClass.dbc and SkillLine.dbc> <patch-Z in> <patch-Z out>
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpq


def rename(data, changes):
    """changes: [(a record's test, {field: text})]"""
    n, fields, size, _ = struct.unpack_from('<4I', data, 4)
    rows = [list(struct.unpack_from('<%dI' % fields, data, 20 + i * size)) for i in range(n)]
    strings = bytearray(data[20 + n * size:])
    done = 0
    for test, texts in changes:
        for row in rows:
            if test(row):
                for field, text in texts.items():
                    row[field] = len(strings)
                    strings += text.encode() + b'\0'
                done += 1
    assert done == len(changes), 'a record is missing'
    body = b''.join(struct.pack('<%dI' % fields, *r) for r in rows)
    return b'WDBC' + struct.pack('<4I', n, fields, size, len(strings)) + body + bytes(strings)


if __name__ == '__main__':
    dbc, src, out = sys.argv[1:4]
    read = lambda name: open(os.path.join(dbc, name), 'rb').read()
    a = mpq.Archive(src)
    names = [l for l in a.read('(listfile)').decode('latin1').replace('\r', '').split('\n') if l and l != '(listfile)']
    files = {n: a.read(n) for n in names}
    files['DBFilesClient\\ItemSubClass.dbc'] = rename(read('ItemSubClass.dbc'), [
        (lambda r: r[0] == 4 and r[1] == 3, {10: 'Armor', 19: 'Armor'})])
    files['DBFilesClient\\SkillLine.dbc'] = rename(read('SkillLine.dbc'), [
        (lambda r: r[0] == 413, {3: 'Armor', 12: 'Allows the wearing of armor.'}),
        (lambda r: r[0] == 415, {3: 'Cloaks', 12: 'Allows the wearing of cloaks.'})])
    mpq.write_archive(out, files)
    print('ok', len(files), os.path.getsize(out))
