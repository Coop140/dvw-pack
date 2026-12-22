"""Camera positions for the pictures. Positions are lane-local metres, or world metres with no lane.

plan = name of a building: then the positions are in that building's own plan coordinates.
az = compass side of the sunset, picked so the sky glows behind the subject.
"""


def S(lane, pos, look, lens=24, az=None, light=None, **k):
    d = dict(pos=pos, look=look, lens=lens, light={**({} if az is None else {"az": az}), **(light or {})}, **k)
    if lane:
        d["lane"] = lane
    return d


ROOM = dict(rooms=.34)                                  # homes: lit by their own ceiling lamps
SHOTS = {
    "site_air": S(0, (345, -806, 188), (134, -395, 47), 27, 318, dict(sun_el=7, sun=1.5, sky=1.75, exposure=1.7, lights=2.8), grass=False),
    "site_day": S(0, (345, -806, 188), (134, -395, 47), 27, 235, mode="day", grass=False),
    "site_top": S(0, (136, -308.6, 900), (136, -308.5, 0), 48, mode="day", grass=False),
    "main_road": S(0, (133.4, -289, 1.75), (143, -334, 3.6), 24, 196),
    "01_plaza": S(1, (12.6, -4.0, 1.85), (-13, 14, 4.6), 21, 300),
    "01_main": S(1, (-40.5, -16.9, 1.75), (-8, -8.6, 3.0), 24, 78),
    "01_ring": S(1, (-66.6, 24.0, 1.75), (-63, -6, 3.0), 24, 170),
    "01_market": S(1, (10.6, 18.6, 1.75), (13.6, 38, 2.0), 22, 10),
    "01_lane": S(1, (-100.6, -23, 1.75), (-101.4, 12, 2.6), 24, 350),
    "01_entry": S(1, (-53.2, -80.8, 1.75), (-60.4, -60, 3.4), 23, 330),
    "02_docks": S(2, (1.6, -16.6, 1.75), (-19, -4.6, 3.3), 21, 292),
    "02_racking": S(2, (34.6, 3.2, 1.7), (12, 20, 2.6), 20, 300, plan="L02_warehouse_a", mode="inside"),
    "03_gate": S(3, (-38.6, -22.6, 1.75), (-14, -23.4, 4.4), 21, 85),
    "03_yard": S(3, (-10.2, -10.4, 1.75), (3.0, 1.2, 4.3), 20, 55),
    "03_family": S(3, (10.7, 4.6, 1.6), (7.5, .9, 1.05), 18, 60, ROOM, plan="L03_main_house", mode="inside"),
    "04_street": S(4, (46, 26.8, 1.75), (-2, 25.2, 2.4), 26, 272),
    "04_home": S(4, (4.0, 1.0, 1.6), (1.3, 7.6, 1.2), 19, 60, ROOM, plan="L04_house_colonial", mode="inside"),
    "05_front": S(5, (-27.5, -13.6, 1.7), (6, -5.2, 6.6), 20, 70),
    "05_entry": S(5, (-52, -17.5, 1.75), (-33, -9.4, 3.0), 26, 62),
    "05_start": S(5, (-33.6, -8.0, 1.75), (-30.4, -18, 1.6), 24, 200),
    "05_lobby": S(5, (21.9, .8, 1.65), (28.6, 8.4, 1.85), 18, 60, plan="L05_hotel", mode="inside"),
    "05_corridor": S(5, (1.2, 8.9, 5.65), (40, 8.5, 5.35), 22, 60, plan="L05_hotel", mode="inside"),
    "06_front": S(6, (-27.6, -7.0, 1.7), (-12, 2.8, 4.4), 21, 62),
    "06_floor": S(6, (10.0, 19.0, 1.7), (28, 9.6, 2.5), 19, 60, plan="L06_night_club", mode="inside"),
    "07_yard": S(7, (34.6, -.9, 1.7), (-24, 5.0, 6.0), 23, 280),
    "07_flat": S(7, (17.6, .6, 1.6), (14.3, 3.7, 1.15), 17, 60, ROOM, plan="L07_block_a", mode="inside"),
    "08_home": S(8, (24.4, 7.6, 1.7), (8.0, 14.0, 2.3), 21, 112, plan="L08_compound_1"),
    "08_alley": S(8, (-25.5, -4.0, 1.7), (4, -.2, 2.3), 24, 92),
    "08_square": S(8, (13.6, -1.9, 1.7), (-5, 2.4, 2.1), 22, 280),
    "09_ramp": S(9, (32.4, -25.0, 1.8), (8, -25.3, -.2), 23, 268),
    "09_square": S(9, (6.9, 5.4, 1.7), (-9, -4.0, 3.0), 21, 262),
    "09_tunnel": S(9, (.35, -20.6, -1.95), (-.1, 4, -2.25), 20, 268, plan="L09_tunnels", mode="inside"),
    "10_front": S(10, (-35.6, -11.6, 1.7), (-19, 2.6, 4.4), 20, 62),
    "10_shop": S(10, (15.6, 1.6, 1.7), (17.7, 22, 2.5), 18, 62, plan="L10_warehouse_b", mode="inside"),
    "11_bow": S(11, (50.6, -13.5, 1.7), (20, .5, 5.6), 20, 285),
    "11_deck": S(11, (6.7, -3.3, 11.0), (-20, .6, 9.9), 18, 262, plan="L11_ship"),
    "11_hold": S(11, (3.4, 2.2, 3.9), (-24, -1.0, 5.6), 19, 262, plan="L11_ship", mode="inside"),
    "11_engine": S(11, (-33.4, 2.6, 3.9), (-37.0, -.7, 3.4), 16, 262, dict(exposure=1.15), plan="L11_ship", mode="inside"),
    "11_bridge": S(11, (-28.5, -4.1, 17.35), (-27.2, 1.6, 16.6), 18, 262, dict(exposure=1.0), plan="L11_ship", mode="inside"),
    # plain daylight, sun behind the camera
    "01_main_day": S(1, (-40.5, -16.9, 1.75), (-8, -8.6, 3.0), 24, 205, mode="day"),
    "04_street_day": S(4, (46, 26.8, 1.75), (-2, 25.2, 2.4), 26, 140, mode="day"),
    "08_square_day": S(8, (13.6, -1.9, 1.7), (-5, 2.4, 2.1), 22, 150, mode="day"),
}
