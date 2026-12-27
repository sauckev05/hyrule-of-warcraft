#!/usr/bin/env python3
"""Professions (user, 2026-12-26): the client's half, into patch-Z. The professions' own spells (Blacksmithing, Smelting...)
and Disenchant get the "do not display" mark, so they leave the spellbook: a trainer does the work now. Gathering (Fishing,
Find Herbs, Find Minerals) stays. Tailoring, with the leatherworking that is left, is called Outfitting: the skill
(SkillLine 197) and the kinds of recipe (ItemSubClass 9: 1 leatherworking, 2 tailoring).

    professions_client.py <patch-Z in> <patch-Z out>
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpq
from armor_type_names import rename

TRADE_SKILL, DISENCHANT = 47, 13262
KEEP = {2842, 5149, 5170}               # Poisons, Beast Training, Disguise: not professions
HIDE = 0x80

if __name__ == '__main__':
    src, out = sys.argv[1:3]
    a = mpq.Archive(src)
    names = [l for l in a.read('(listfile)').decode('latin1').replace('\r', '').split('\n') if l and l != '(listfile)']
    files = {n: a.read(n) for n in names}
    spells = bytearray(files['DBFilesClient\\Spell.dbc'])
    n, fields, size, _ = struct.unpack_from('<4I', spells, 4)
    hidden = 0
    for i in range(n):
        at = 20 + i * size
        spell, = struct.unpack_from('<I', spells, at)
        attributes, = struct.unpack_from('<I', spells, at + 6 * 4)
        effects = struct.unpack_from('<3I', spells, at + 61 * 4)
        if (TRADE_SKILL in effects or spell == DISENCHANT) and spell not in KEEP:
            struct.pack_into('<I', spells, at + 6 * 4, attributes | HIDE)
            hidden += 1
    files['DBFilesClient\\Spell.dbc'] = bytes(spells)
    files['DBFilesClient\\SkillLine.dbc'] = rename(files['DBFilesClient\\SkillLine.dbc'], [
        (lambda r: r[0] == 197, {3: 'Outfitting', 12: 'Makes cloaks, bags, armor kits, quivers and shirts.'})])
    files['DBFilesClient\\ItemSubClass.dbc'] = rename(files['DBFilesClient\\ItemSubClass.dbc'], [
        (lambda r: r[0] == 9 and r[1] == 1, {10: 'Outfitting'}), (lambda r: r[0] == 9 and r[1] == 2, {10: 'Outfitting'})])
    mpq.write_archive(out, files)
    b = mpq.Archive(out)
    assert all(b.read(k) == v for k, v in files.items())
    print('ok', hidden, 'hidden', len(files), 'files', os.path.getsize(out))
