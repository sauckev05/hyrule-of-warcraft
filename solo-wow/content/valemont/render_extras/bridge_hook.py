import sys
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/content/valemont')
import duskwood_bridge as DB
R.wmo_object('covered', DB.COVERED, DB.NEW, R.wood_col)
if os.environ.get('DD'): exec(open('/tmp/v2/dd_hook.py').read())
