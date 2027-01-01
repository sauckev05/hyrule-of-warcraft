"""Tests CLEAN-OLD-FILES.bat on real Windows, on a made-up folder. python test_cleanup.py"""
import os, shutil, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
S, D, U, DL = 'AzerothSolo/server/', 'SoloCraft 1.12.1/Data/', 'ZeldaWoW/_update/', '_download/'
KEEP = ['ZeldaWoW/benilla.exe', 'ZeldaWoW/benilla-galahad.exe', 'ZeldaWoW/benilla.before-reach.exe', 'ZeldaWoW/benilla.before-beasts.exe',
  'ZeldaWoW/PLAY-ZELDA-DEBUG.bat.before-zmark', 'ZeldaWoW/PLAY-GALAHAD.bat', S+'mangosd.exe', S+'mangosd-1.exe', S+'mangosd.before-chests.exe',
  S+'mangosd.before-step2cards.exe', S+'mangosd.before-borrow.exe', S+'mangosd.before-galahad.conf', S+'mangosd.conf', S+'mangosd.conf.before-rage',
  S+'006_mastery.sql.before-armor', S+'bot_test_results.log', S+'bot_test_results_20261010_015622.log', S+'zelda-sql/006_mastery.sql',
  D+'patch-Z.MPQ', D+'terrain.MPQ', D+'patch-N.MPQ', D+'patch-V.MPQ', D+'patch-N.MPQ.skin-old', D+'patch-N.MPQ.skin-mother', D+'patch-N.MPQ.skin-middle',
  D+'patch-Z.MPQ.before-professions', D+'patch-Z.MPQ.before-curve', D+'patch-V.MPQ.before-chests', D+'patch-V.MPQ.before-bridge',
  D+'patch-N.MPQ.before-browtwirl', D+'patch-N.MPQ.skin-old.before-browtwirl', D+'patch-N.MPQ.skin-mother.before-browtwirl',
  DL+'srv1/realmd.exe', DL+'srv30/notes.sql', DL+'belts.tar', 'AzerothSolo/PLAY.bat', 'Models/x.obj', 'AzerothSolo/mariadb-data/characters.ibd']
GO = ['ZeldaWoW/benilla.before-airjump.exe', 'ZeldaWoW/benilla.before-belt.exe', 'ZeldaWoW/benilla.before-key2v2.exe', S+'mangosd.before-step1.exe',
  S+'mangosd.before-untest2.exe', S+'mangosd.before-armor.exe', S+'bot_test_results_20261010_005321.log', D+'patch-Z.before-belt.MPQ.bak',
  D+'patch-Z.before-T2b.MPQ.bak', D+'patch-Z.MPQ.before-armor', D+'patch-V.MPQ.before-doors', D+'patch-N.MPQ.before-distfix',
  D+'patch-N.MPQ.skin-old.before-ingamefix', D+'patch-N.MPQ.skin-mother.before-ingamefix', U+'benilla.exe.part0', U+'benilla.new.exe', U+'mangosd.nov06.exe',
  U+'mangosd.new.exe', U+'patch-Z.MPQ', U+'JOIN-NEW-CLIENT.bat', DL+'ZeldaWoW.zip', DL+'ZeldaWoW.zip.part00', DL+'srv1/mangosd.exe', DL+'srv1/mangosd.exe.part00',
  DL+'srv17/benilla.part08', DL+'srv17/benilla.old.exe', DL+'srv17/benilla.exe', DL+'srv13/mangosd.part01', DL+'srv30/part00', DL+'srv32/mangosd.exe.part01',
  'AzerothSolo/UPDATE.bat', 'AzerothSolo/INSTALL-HEAVY-BLOWS.bat']
bad = 0
def files(r): return sorted(os.path.relpath(os.path.join(a, f), r).replace('\\', '/') for a, _, fs in os.walk(r) for f in fs)
def run(answers, left, place=True):
    global bad
    root = os.path.join(tempfile.mkdtemp(), 'New folder'); os.makedirs(root)
    for f in KEEP + GO + ['SoloCraft.rar']:
        p = os.path.join(root, f); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as h: h.write(b'' if '005321' in f or f.endswith('results.log') else b'x' * (3 << 20))
    if not place: os.remove(os.path.join(root, 'ZeldaWoW/benilla.exe')); left = [f for f in left if f != 'ZeldaWoW/benilla.exe']
    shutil.copy(os.path.join(here, 'CLEAN-OLD-FILES.bat'), root)
    a = os.path.join(root, '..', 'answers.txt'); open(a, 'w').write(''.join(x + '\n' for x in answers) + '\n\n')
    r = subprocess.run(['cmd', '/c', os.path.join(root, 'CLEAN-OLD-FILES.bat')], stdin=open(a), capture_output=True, text=True, cwd='C:\\')
    got = [f for f in files(root) if f != 'CLEAN-OLD-FILES.bat']; ok = got == sorted(left)
    print('=====', answers, 'in place' if place else 'wrong folder', 'OK' if ok else 'WRONG'); print(r.stdout, r.stderr)
    if not ok: bad = 1; print('not there:', set(left) - set(got), 'still there:', set(got) - set(left))
run(['no', 'no'], KEEP + GO + ['SoloCraft.rar'])
run(['', ''], KEEP + GO + ['SoloCraft.rar'])
run(['YES', 'no'], KEEP + ['SoloCraft.rar'])
run(['yes', 'yes'], KEEP)
run(['YES', 'YES'], KEEP + GO + ['SoloCraft.rar'], place=False)
sys.exit(bad)
