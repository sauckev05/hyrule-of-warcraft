# Getting into bed (and, played backwards, out of it): she stands with her back to the long side of the bed, puts her hands
# on the mattress behind her and hops up to sit on its edge, tucks her knees up onto the bed, then rolls onto her right
# side, curled up, into the sleep pose. Exec'd after plush_play.py (it needs SLEEP). Her model frame: x forward (away
# from the bed), y her left (toward the foot), z up; she starts standing at the origin.
# The bed: mattress top BED_H above her floor, its edge BED_EDGE behind her; she ends lying with her root BED_X behind.
import os
BED_H = float(os.environ.get('BED_H', '0.546'))       # mattress top (yd): the canopy bed at 0.6, the test bed at 0.64
BED_EDGE = float(os.environ.get('BED_EDGE', '-0.32')) # the mattress edge behind her heels
BED_X = float(os.environ.get('BED_X', '-0.86'))       # where she lies (her root), well inside the edge
_c = clips
_cend = _c._croot[-1][1]                               # her root on the 0.32 chair, seated
SEAT_DX = BED_EDGE - 0.17                              # hips as far onto the bed edge as on the chair's seat
SEAT_DZ = _cend[2] + (BED_H - 0.32)
T_SIT, T_TUCK, T_LIE = 1.25, 1.95, 3.1
CD = 3.3
_slp = lambda b: SLEEP['rot'][b][0][1]
_sl_ik = {s: SLEEP['ik'][s][0][1] for s in ('r', 'l')}
_sl_aim = SLEEP['aim']['r'][0][1]
LIE_Z = SLEEP['move'][_c.ROOT][0][1][2]
_hand_bed = lambda s: (-1, BED_EDGE - 0.07, s * 0.19, BED_H + 0.03, 1.0, -0.6, s * 0.6, -0.2)
CLIMB = dict(name='bed_climb', look_='day', dur=CD, base=_c.STAND, cam='low', chokerout=1.0, undershade=True,
    calm=[(0, 0.0), (0.5, 1.0)],
    rot={_c.ROOT: [(0, (0, 0, 0)), (T_TUCK, (0, 0, 0)), (T_TUCK + 0.35, (25, 0, 0)), (T_LIE, (90, 0, 0)), (CD, (90, 0, 0))],
         # legs (hip pitch, knee, ankle) per side: a little dip, the hop up to sitting with the shins hanging over the edge,
         # the knees pulled up onto the bed, then the sleep pose's curl
         15: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, -28, 0)), (0.95, (0, -70, 0)), (T_SIT, (0, -85, 0)), (T_TUCK, (0, -118, 0)), (T_LIE, _slp(15)), (CD, _slp(15))],
         18: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, 48, 0)), (0.95, (0, 70, 0)), (T_SIT, (0, 72, 0)), (T_TUCK, (0, 128, 0)), (T_LIE, _slp(18)), (CD, _slp(18))],
         27: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, -22, 0)), (0.95, (0, 10, 0)), (T_SIT, (0, 15, 0)), (T_TUCK, (0, 25, 0)), (T_LIE, _slp(27)), (CD, _slp(27))],
         14: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, -28, 0)), (0.95, (0, -70, 0)), (T_SIT, (0, -88, 0)), (T_TUCK, (-8, -112, 0)), (T_LIE, _slp(14)), (CD, _slp(14))],
         17: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, 48, 0)), (0.95, (0, 70, 0)), (T_SIT, (0, 68, 0)), (T_TUCK, (0, 120, 0)), (T_LIE, _slp(17)), (CD, _slp(17))],
         25: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, -22, 0)), (0.95, (0, 10, 0)), (T_SIT, (0, 15, 0)), (T_TUCK, (0, 25, 0)), (T_LIE, _slp(25)), (CD, _slp(25))],
         11: [(0, (0, 0, 0)), (T_TUCK, (0, 0, 0)), (T_LIE, _slp(11)), (CD, _slp(11))],
         _c.SPINE: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, 16, 0)), (0.95, (0, 8, 0)), (T_SIT, (0, 2, 0)), (T_TUCK, (0, 14, 0)), (T_LIE, (0, 12, 0)), (CD, (0, 12, 0))],
         _c.HEAD: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (0, 10, 0)), (T_SIT, (0, 4, 0)), (T_TUCK, (0, 8, 0)), (T_LIE, (0, 0, 0)), (CD, (0, 0, 0))]},
    move={_c.ROOT: [(0, (0, 0, 0)), (0.3, (0, 0, 0)), (0.62, (-0.03, 0, -0.07)), (0.98, (SEAT_DX, 0, SEAT_DZ + 0.02)), (T_SIT, (SEAT_DX, 0, SEAT_DZ)),
                    (T_TUCK, (SEAT_DX - 0.08, 0, SEAT_DZ + 0.02)), (T_LIE, (BED_X, 0, LIE_Z + BED_H)), (CD, (BED_X, 0, LIE_Z + BED_H))]},
    skirt=[(0, (1.0, 1.0)), (T_TUCK, (1.0, 1.0)), (T_LIE, SLEEP['skirt'][0][1]), (CD, SLEEP['skirt'][0][1])],
    skirtsit=[(0, 0.0), (0.5, 0.0), (T_SIT, 1.0), (CD, 1.0)],
    ik={'r': [(0, _hand_bed(-1)[:4] + (0.0,) + _hand_bed(-1)[5:]), (0.3, _hand_bed(-1)[:4] + (0.0,) + _hand_bed(-1)[5:]), (0.6, _hand_bed(-1)), (T_SIT + 0.1, _hand_bed(-1)),
               (T_TUCK + 0.2, (-1, BED_EDGE - 0.25, -0.30, BED_H + 0.05, 1.0, -0.6, -0.6, -0.2)), (T_LIE, _sl_ik['r']), (CD, _sl_ik['r'])],
        'l': [(0, _hand_bed(1)[:4] + (0.0,) + _hand_bed(1)[5:]), (0.3, _hand_bed(1)[:4] + (0.0,) + _hand_bed(1)[5:]), (0.6, _hand_bed(1)), (T_SIT + 0.1, _hand_bed(1)),
               (T_TUCK, (-1, BED_EDGE - 0.12, 0.22, BED_H + 0.04, 1.0, -0.6, 0.6, -0.2)), (T_LIE, _sl_ik['l']), (CD, _sl_ik['l'])]},
    aim={'r': [(0, (0.0,) + _sl_aim[1:]), (T_TUCK + 0.3, (0.0,) + _sl_aim[1:]), (T_LIE, _sl_aim), (CD, _sl_aim)]},
    closed=[(0, 0.0), (T_LIE - 0.4, 0.0), (CD, 1.0)],
    brows=[(0, (0, 0, 0, 0, 0, 0)), (T_LIE - 0.4, (0, 0, 0, 0, 0, 0)), (CD, SLEEP['brows'][0][1])],
    blush=[(0, 0.0), (T_LIE - 0.4, 0.0), (CD, SLEEP['blush'][0][1])],
    look=[(0, (0, 0)), (0.3, (0, -0.0010)), (T_SIT, (0, -0.0006)), (T_TUCK, (0, 0)), (CD, (0, 0))],
    blinks=[0.2, 1.5])
# the head: part of each turn goes to the neck (as split_nod does), ending on the sleep pose's own head and neck
_hk = CLIMB['rot'].pop(_c.HEAD)
CLIMB['rot'][_c.HEAD] = [(t, (r[0] * 0.6, r[1] * 0.55, r[2] * 0.65)) for t, r in _hk[:-2]] + [SLEEP['rot'][_c.HEAD][0][:1] and (T_LIE, SLEEP['rot'][_c.HEAD][0][1]), (CD, SLEEP['rot'][_c.HEAD][0][1])]
CLIMB['rot']['neck'] = [(t, (r[0] * 0.4, r[1] * 0.45, r[2] * 0.35)) for t, r in _hk[:-2]] + [(T_LIE, SLEEP['rot']['neck'][0][1]), (CD, SLEEP['rot']['neck'][0][1])]
