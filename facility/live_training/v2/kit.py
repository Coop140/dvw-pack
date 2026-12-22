"""Mesh builder, materials and shared props for the Live Training build (Blender 5.2, bpy).

Everything is in metres, z up. Materials have plain names (brick_red, mud_wall ...) so they can be
swapped for the game's own textures by name.
"""
import math
import os
import random
import bpy  # first: it brings bmesh and mathutils
import bmesh
import numpy as np
import shapely
from mathutils import Matrix, Vector
import coplanar
from textures import TILE

TEX = os.environ.get("LT_TEX", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex"))

# name: (texture, tint, roughness, normal strength, weather 0..1, metallic)
MATS = {
    "gravel": ("gravel", (1.18, 1.14, 1.06), .95, 1.0, 0, 0), "dirt": ("dirt", (1, 1, 1), .95, 1.0, 0, 0), "grass": ("grass", (1, 1, 1), .95, .8, 0, 0),
    "concrete": ("concrete", (1, 1, 1), .88, .8, .5, 0), "concrete_dark": ("concrete", (.62, .62, .62), .9, .8, .5, 0), "concrete_new": ("concrete", (1.12, 1.12, 1.1), .86, .8, .25, 0),
    "cmu": ("cmu", (1, 1, 1), .9, 1, .6, 0), "cmu_white": ("cmu", (1.35, 1.35, 1.32), .85, 1, .6, 0), "cmu_sand": ("cmu", (1.22, 1.08, .86), .9, 1, .7, 0),
    "brick_red": ("brick", (1, 1, 1), .88, 1, .6, 0), "brick_dark": ("brick", (.66, .62, .62), .88, 1, .6, 0), "brick_paint": ("brick", (1.5, 2.2, 2.4), .8, .8, .35, 0),
    "mud_wall": ("mud", (1, 1, 1), .96, 1, .5, 0), "mud_light": ("mud", (1.14, 1.12, 1.08), .96, 1, .5, 0), "mud_dark": ("mud", (.84, .82, .80), .96, 1, .4, 0), "mud_roof": ("mud", (.95, .93, .9), .97, 1, 0, 0),
    "stucco_white": ("stucco", (1, 1, 1), .88, 1, .7, 0), "stucco_cream": ("stucco", (1, .93, .78), .88, 1, .7, 0), "stucco_sand": ("stucco", (.93, .80, .62), .9, 1, .8, 0), "stucco_grey": ("stucco", (.72, .71, .69), .9, 1, .8, 0),
    "stucco_blue": ("stucco", (.42, .62, .74), .88, 1, .8, 0), "stucco_pink": ("stucco", (.90, .58, .50), .88, 1, .8, 0), "stucco_yellow": ("stucco", (.95, .74, .36), .88, 1, .8, 0), "stucco_green": ("stucco", (.50, .68, .52), .88, 1, .8, 0), "stucco_terra": ("stucco", (.78, .42, .28), .88, 1, .8, 0),
    "stucco_band": ("stucco", (.42, .36, .31), .9, 1, .5, 0),
    "siding_white": ("siding", (1, 1, 1), .6, 1, .35, 0), "siding_blue": ("siding", (.50, .60, .70), .6, 1, .35, 0), "siding_sage": ("siding", (.62, .68, .56), .6, 1, .35, 0), "siding_tan": ("siding", (.86, .76, .60), .6, 1, .35, 0), "siding_grey": ("siding", (.60, .61, .62), .6, 1, .35, 0), "siding_red": ("siding", (.52, .22, .18), .6, 1, .35, 0), "siding_yellow": ("siding", (.95, .84, .56), .6, 1, .35, 0),
    "shingle_grey": ("shingle", (1.05, 1.05, 1.08), .95, 1, 0, 0), "shingle_brown": ("shingle", (1.15, .95, .78), .95, 1, 0, 0), "shingle_dark": ("shingle", (.66, .66, .70), .95, 1, 0, 0),
    "claytile": ("claytile", (1, 1, 1), .85, 1, 0, 0),
    "clad_grey": ("corrugated", (.80, .83, .86), .5, 1, .45, .0), "clad_blue": ("corrugated", (.28, .40, .54), .5, 1, .45, 0), "clad_white": ("corrugated", (1, 1, .98), .5, 1, .5, 0), "clad_rust": ("corrugated", (.62, .44, .34), .75, 1, .9, 0), "zinc": ("corrugated", (.72, .74, .76), .48, 1, .8, .25), "clad_green": ("corrugated", (.34, .46, .38), .5, 1, .5, 0),
    "planks": ("planks", (1, 1, 1), .8, 1, .4, 0), "planks_grey": ("planks", (.86, .92, .98), .85, 1, .5, 0), "planks_dark": ("planks", (.50, .44, .40), .75, 1, .3, 0), "fence_wood": ("planks", (1.12, 1.0, .86), .85, 1, .6, 0),
    "plywood": ("plywood", (1, 1, 1), .75, 1, 0, 0), "timber": ("planks", (1.05, .92, .74), .8, .6, .2, 0),
    "plaster": ("stucco", (.96, .94, .89), .9, .6, 0, 0), "plaster_dark": ("stucco", (.13, .12, .14), .8, .6, 0, 0), "tile_wall": ("tile", (1.15, 1.18, 1.18), .4, .8, 0, 0), "steel_wall": ("paint", (.80, .84, .82), .5, 1, 0, 0),
    "ceiling": ("stucco", (1.02, 1.01, .99), .92, .4, 0, 0), "tile_floor": ("tile", (.92, .90, .86), .35, .8, 0, 0), "wood_floor": ("woodfloor", (1, 1, 1), .45, 1, 0, 0), "carpet": ("carpet", (.52, .30, .26), .95, 1, 0, 0), "carpet_grey": ("carpet", (.55, .58, .62), .95, 1, 0, 0), "steel_floor": ("rust", (.42, .46, .46), .55, 1, 0, .2),
    "roof_felt": ("rooffelt", (1, 1, 1), .95, 1, 0, 0), "roof_light": ("rooffelt", (1.45, 1.42, 1.36), .95, 1, 0, 0),
    "trim_white": ("paint", (.98, .98, .96), .5, .5, .3, 0), "trim_dark": ("paint", (.12, .12, .13), .45, .5, .1, 0), "trim_brown": ("paint", (.28, .19, .13), .55, .5, .2, 0), "alu": ("paint", (.62, .64, .66), .35, .5, .2, .7), "steel_grey": ("paint", (.44, .46, .48), .5, .6, .3, .3), "galv": ("paint", (.62, .64, .65), .45, .6, .3, .6),
    "paint_yellow": ("rust", (.95, .68, .08), .5, 1, .3, 0), "paint_red": ("rust", (.62, .09, .07), .5, 1, .3, 0), "paint_green": ("paint", (.07, .33, .15), .5, 1, .3, 0), "paint_blue": ("rust", (.10, .24, .42), .5, 1, .3, 0), "paint_olive": ("rust", (.27, .29, .19), .6, 1, .4, 0), "paint_white": ("rust", (.92, .92, .90), .5, 1, .3, 0), "paint_orange": ("rust", (.85, .30, .06), .5, 1, .3, 0),
    "hull_blue": ("rust", (.075, .115, .18), .5, 1, 0, 0), "hull_red": ("rust", (.42, .10, .075), .6, 1, 0, 0), "deck_green": ("rust", (.20, .30, .25), .7, 1, 0, 0), "deck_red": ("rust", (.40, .15, .11), .7, 1, 0, 0), "ship_white": ("rust", (.93, .93, .90), .5, 1, 0, 0), "ship_buff": ("rust", (.80, .60, .32), .5, 1, 0, 0),
    "rusty": ("rust", (.62, .45, .36), .8, 1, .5, .2), "rubber": ("paint", (.045, .045, .045), .9, 1, 0, 0), "canvas_green": ("carpet", (.36, .42, .27), .95, 1, 0, 0), "canvas_tan": ("carpet", (.92, .78, .55), .95, 1, 0, 0), "cloth_white": ("carpet", (1.35, 1.32, 1.25), .95, 1, 0, 0), "cloth_red": ("carpet", (.75, .16, .13), .95, 1, 0, 0), "cloth_blue": ("carpet", (.25, .40, .66), .95, 1, 0, 0),
    "sand_bag": ("carpet", (1.0, .86, .62), .95, 1, .4, 0), "bark": ("bark", (1, 1, 1), .95, 1, 0, 0), "soil": ("dirt", (.55, .48, .42), .97, 1, 0, 0),
    "black": (None, (.012, .012, .013), .85, 0, 0, 0), "bulb": (None, (1, .92, .78), .5, 0, 0, 0), "neon_pink": (None, (1, .12, .45), .5, 0, 0, 0), "neon_blue": (None, (.10, .45, 1), .5, 0, 0, 0),
    "leaf_oak": (None, (.105, .160, .040), .75, 0, 0, 0), "leaf_light": (None, (.140, .185, .055), .75, 0, 0, 0), "needle": (None, (.074, .112, .040), .8, 0, 0, 0), "needle_blue": (None, (.070, .104, .056), .8, 0, 0, 0), "grass_blade": (None, (.135, .155, .055), .85, 0, 0, 0), "grass_dry": (None, (.30, .255, .125), .85, 0, 0, 0),
    "sign_white": (None, (.86, .86, .84), .6, 0, 0, 0), "sign_black": (None, (.02, .02, .022), .6, 0, 0, 0), "sign_orange": (None, (1.0, .15, .008), .55, 0, 0, 0), "sign_green": (None, (.02, .24, .08), .55, 0, 0, 0), "sign_red": (None, (.52, .02, .02), .55, 0, 0, 0),
}
# average linear colour of each texture, so a material can be set to an exact shade
MEAN = {"bark": (.0585, .0398, .0262), "brick": (.2787, .1182, .0816), "carpet": (.2914, .2749, .2512), "claytile": (.2713, .091, .0458), "cmu": (.3286, .309, .271), "concrete": (.327, .3053, .2688),
        "corrugated": (.5387, .5503, .5503), "dirt": (.2598, .1812, .1058), "grass": (.106, .1119, .0334), "gravel": (.1657, .1433, .1164), "mud": (.4002, .2731, .1556), "paint": (.7015, .7015, .6875),
        "planks": (.2372, .1625, .0899), "plywood": (.5512, .3675, .1771), "rooffelt": (.1811, .1718, .1515), "rust": (.5151, .4784, .4484), "shingle": (.0998, .0915, .0837), "siding": (.702, .6888, .6522),
        "stucco": (.677, .6555, .6073), "tile": (.5151, .4803, .4177), "woodfloor": (.2392, .1118, .045), "panel": (.3468, .3468, .3468), "board": (.2644, .2644, .2543), "stone": (.2256, .1893, .1548), "batten": (.3137, .3137, .3137), "plate": (.56, .5453, .5221)}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v)


# DVW facility look and the dark real-world finishes: (texture, sRGB shade, roughness, relief, weather, metal)
DARK = {
    "dvw_clad": ("corrugated", "#26282C", .46, 1, .12, .15), "dvw_seam": ("batten", "#3A3D42", .50, 1, .10, .2), "dvw_block": ("cmu", "#6A6967", .88, 1, .35, 0), "dvw_batten": ("batten", "#24262A", .40, 1, .08, .2), "dvw_panel": ("panel", "#2C2E32", .42, 1, .10, .1), "dvw_black": ("panel", "#1D1E20", .36, 1, .08, .15), "dvw_trim": ("paint", "#1D1E20", .42, .4, .05, .2),
    "dvw_roof": ("rooffelt", "#33353A", .92, 1, 0, 0), "dvw_conc": ("concrete", "#7C7A76", .62, .8, .35, 0), "dvw_board": ("board", "#6A6967", .80, 1, .35, 0), "tunnel_wall": ("board", "#737577", .85, .35, .55, 0), "dvw_stone": ("stone", "#77716A", .86, 1, .25, 0), "dvw_paving": ("concrete", "#8B8883", .22, .35, .15, 0),
    "dvw_gloss": ("concrete", "#353536", .13, .25, 0, 0), "dvw_in": ("stucco", "#7A7A79", .85, .5, 0, 0), "dvw_floor": ("concrete", "#8B8883", .20, .3, 0, 0), "dvw_ceil": ("paint", "#2C2D2F", .8, .4, 0, 0), "dvw_letter": (None, "#C9C8C4", .55, 0, 0, 0), "dvw_ply": ("plywood", "#C39D68", .75, 1, 0, 0),
    "render_char": ("stucco", "#3E4043", .9, 1, .45, 0), "render_black": ("stucco", "#26272A", .9, 1, .35, 0), "render_grey": ("stucco", "#555657", .9, 1, .55, 0), "render_stone": ("stucco", "#5F594F", .9, 1, .55, 0), "render_clay": ("stucco", "#4F3C33", .9, 1, .6, 0),
    "render_olive": ("stucco", "#4B4E40", .9, 1, .6, 0), "render_slate": ("stucco", "#3C444B", .9, 1, .6, 0), "render_ochre": ("stucco", "#5D503B", .9, 1, .6, 0), "render_bone": ("stucco", "#69645C", .9, 1, .65, 0), "render_rust": ("stucco", "#4A322A", .9, 1, .6, 0), "render_band": ("stucco", "#2B2A29", .9, 1, .4, 0),
    "brick_black": ("brick", "#2F2C2B", .86, 1, .4, 0), "brick_char": ("brick", "#403A37", .88, 1, .5, 0), "brick_ox": ("brick", "#45332C", .88, 1, .55, 0),
    "side_char": ("siding", "#3D3F43", .6, 1, .25, 0), "side_black": ("siding", "#26282B", .6, 1, .2, 0), "side_green": ("siding", "#333E36", .6, 1, .25, 0), "side_navy": ("siding", "#28313C", .6, 1, .25, 0), "side_stone": ("siding", "#66635C", .6, 1, .3, 0), "side_bone": ("siding", "#7A766D", .6, 1, .35, 0), "side_wine": ("siding", "#482C2C", .6, 1, .25, 0),
    "cedar": ("planks", "#8A5A35", .55, 1, .08, 0), "cedar_dark": ("planks", "#8A5A35", .60, 1, .10, 0), "timber_black": ("planks", "#292724", .74, 1, .15, 0), "fence_dark": ("planks", "#403630", .85, 1, .4, 0),
    "mud_wall": ("mud", "#5F5345", .96, 1, .45, 0), "mud_light": ("mud", "#6B5E4E", .96, 1, .45, 0), "mud_dark": ("mud", "#4C4238", .96, 1, .35, 0), "mud_roof": ("mud", "#544D44", .97, 1, 0, 0),
    "cpanel": ("panel", "#5F6061", .86, 1, .55, 0), "cpanel_dark": ("panel", "#3F4144", .84, 1, .45, 0), "cpanel_light": ("panel", "#7B7B78", .86, 1, .6, 0),
    "plaster": ("stucco", "#8E8A82", .9, .5, 0, 0), "plaster_dark": ("stucco", "#1D1C1F", .8, .5, 0, 0), "ceiling": ("stucco", "#A29F98", .92, .4, 0, 0), "tile_wall": ("tile", "#9C9B97", .4, .8, 0, 0), "steel_wall": ("paint", "#7E8280", .5, 1, 0, 0),
    "veneer": ("planks", "#6A533C", .5, .35, .05, 0), "drywall": (None, "#A5A096", .92, 0, 0, 0), "drywall_dark": (None, "#46484B", .88, 0, 0, 0), "ceil_white": (None, "#DDDAD2", .92, 0, 0, 0),
    "tile_floor": ("tile", "#5F5E5B", .3, .8, 0, 0), "wood_floor": ("woodfloor", "#5C4634", .42, 1, 0, 0), "carpet": ("carpet", "#3B3A3D", .95, 1, 0, 0), "carpet_grey": ("carpet", "#565A5E", .95, 1, 0, 0), "steel_floor": ("rust", "#44474A", .55, 1, 0, .2),
    "shingle_grey": ("shingle", "#4A4C4F", .95, 1, 0, 0), "shingle_brown": ("shingle", "#3F3730", .95, 1, 0, 0), "shingle_dark": ("shingle", "#303133", .95, 1, 0, 0), "claytile": ("claytile", "#3D2E27", .85, 1, 0, 0),
    "zinc": ("corrugated", "#55585B", .5, 1, .5, .25), "clad_white": ("corrugated", "#6F7173", .55, 1, .2, 0), "clad_rust": ("corrugated", "#5A3E30", .78, 1, .7, 0), "clad_green": ("corrugated", "#39433C", .5, 1, .4, 0), "clad_blue": ("corrugated", "#2E3B49", .5, 1, .35, 0), "clad_grey": ("corrugated", "#55585B", .5, 1, .4, 0),
    "hull_blue": ("plate", "#1E2023", .45, 1, 0, 0), "hull_red": ("plate", "#3A2B27", .6, 1, 0, 0), "deck_green": ("plate", "#3F4346", .7, 1, 0, 0), "deck_red": ("plate", "#34373A", .7, 1, 0, 0), "ship_buff": ("plate", "#3B3E42", .5, 1, 0, 0), "ship_grey": ("plate", "#54575B", .5, 1, 0, 0),
    "paint_yellow": ("rust", "#8A7434", .5, 1, .3, 0), "paint_red": ("rust", "#4E2622", .5, 1, .3, 0), "paint_green": ("paint", "#26352B", .5, 1, .3, 0), "machine": ("paint", "#55625A", .42, 1, .3, 0), "paint_blue": ("rust", "#28323E", .5, 1, .3, 0), "paint_olive": ("rust", "#43463A", .6, 1, .4, 0), "paint_orange": ("rust", "#5A4632", .5, 1, .3, 0), "rusty": ("rust", "#5A4438", .8, 1, .5, .2),
    "cloth_dark": ("carpet", "#2A2A2B", .95, 1, 0, 0), "cloth_red": ("carpet", "#4A2A2A", .95, 1, 0, 0), "cloth_blue": ("carpet", "#36424F", .95, 1, 0, 0), "cloth_white": ("carpet", "#A7A39A", .95, 1, 0, 0), "canvas_tan": ("carpet", "#7C6F5A", .95, 1, 0, 0), "canvas_green": ("carpet", "#454A3B", .95, 1, 0, 0), "sand_bag": ("carpet", "#7A6E58", .95, 1, .4, 0),
    "planks": ("planks", "#6B5642", .8, 1, .4, 0), "planks_grey": ("planks", "#625C54", .85, 1, .5, 0), "planks_dark": ("planks", "#352B24", .75, 1, .3, 0), "timber": ("planks", "#6E573F", .7, .6, .1, 0), "soil": ("dirt", "#3A332B", .97, 1, 0, 0),
    "ship_white": ("plate", "#83827E", .5, 1, .2, 0), "sign_black": (None, "#17181A", .5, 0, 0, 0), "sign_white": (None, "#E9E6DD", .55, 0, 0, 0), "sign_green": (None, "#1E3527", .55, 0, 0, 0), "sign_red": (None, "#17181A", .55, 0, 0, 0), "trim_dark": ("paint", "#1B1C1E", .42, .4, .05, .1), "steel_grey": ("paint", "#4A4D51", .48, .6, .2, .3), "galv": ("paint", "#77797B", .45, .6, .3, .5),
    "fruit_red": (None, "#6E2B22", .55, 0, 0, 0), "fruit_green": (None, "#566331", .55, 0, 0, 0), "fruit_gold": (None, "#8A6A2C", .6, 0, 0, 0), "fruit_brown": (None, "#5B4030", .7, 0, 0, 0), "brass": (None, "#7A6238", .35, 0, 0, .8),
    "dvw_walk": ("concrete", "#7F7C77", .36, .5, .20, 0),
    "stone_dark": (None, "#39393B", .92, 0, 0, 0), "stone_mid": (None, "#545352", .92, 0, 0, 0), "stone_pale": (None, "#72706C", .92, 0, 0, 0), "town_paving": ("concrete", "#686662", .26, .35, .15, 0), "roof_grey": ("rooffelt", "#4C4B49", .95, 1, 0, 0),
    "leaf_oak": (None, "#3F4B25", .75, 0, 0, 0), "leaf_light": (None, "#4B5629", .75, 0, 0, 0), "needle": (None, "#34401F", .8, 0, 0, 0), "needle_blue": (None, "#323E28", .8, 0, 0, 0), "grass_blade": (None, "#3B4427", .85, 0, 0, 0), "grass_dry": (None, "#6B5F40", .85, 0, 0, 0), "grass_plume": (None, "#8D7C58", .9, 0, 0, 0),
}
GAIN = 1.25                          # shades are how things should look, so the paint itself is a little lighter
for _n, (_t, _h, *_r) in DARK.items():
    _c = [v * GAIN for v in lin(_h)]
    MATS[_n] = (_t, tuple(a / b for a, b in zip(_c, MEAN[_t])) if _t else tuple(_c), *_r)
MATS["line_light"] = MATS["spot_light"] = (None, (1.0, .584, .254), .5, 0, 0, 0)       # warm light #FFC98A
MATS["room_light"] = (None, (1.0, .68, .40), .5, 0, 0, 0)            # rooms seen from outside: the same light, a little whiter
MATS["work_light"] = (None, (1.0, .80, .60), .5, 0, 0, 0)            # plain work light below ground: bare concrete stays gray
MATS["lantern"] = (None, (1.0, .56, .24), .5, 0, 0, 0)               # small bulbs in lanterns and light strings
MATS["dvw_orange"] = (None, (1.0, .1441, .0048), .5, 0, 0, 0)
MATS["neon_pink"] = MATS["neon_blue"] = MATS["bulb"] = MATS["line_light"]
EMIT = {"spot_light": 150.0, "bulb": 8.0, "neon_pink": 6.0, "neon_blue": 6.0, "line_light": 10.0, "work_light": 10.0, "room_light": 170.0, "lantern": 55.0, "dvw_orange": 3.0, "glass_milk": 1.1}


def set_lights(k, rooms=1.0):
    """Turn every light material up or down together (1 = as listed). rooms = extra factor for lamps inside rooms."""
    for n, v in EMIT.items():
        m = bpy.data.materials.get(n)
        if m:
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v * k * (rooms if n == "room_light" else 1)
    for m in bpy.data.materials:
        if m.name.startswith("screen_"):
            m.node_tree.nodes["Emission"].inputs[1].default_value = m["glow"] * min(1.5, .4 + .6 * k)
LEAFY = {"leaf_oak", "leaf_light", "needle", "needle_blue", "grass_blade", "grass_dry", "grass_plume"}


def _img(name, data=False):
    im = bpy.data.images.get(name)
    if not im:
        im = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
        im.name = name
        if data:
            im.colorspace_settings.name = "Non-Color"
    return im


def _weather():
    """Node group: broad colour drift, damp dirt at the foot of walls and faint rain streaks."""
    g = bpy.data.node_groups.get("weather")
    if g:
        return g
    g = bpy.data.node_groups.new("weather", "ShaderNodeTree")
    g.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor")
    g.interface.new_socket("Amount", in_out="INPUT", socket_type="NodeSocketFloat")
    g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = g.nodes, g.links
    i, o, pos = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("ShaderNodeNewGeometry")
    n1, n2 = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = .35, 3
    m = N.new("ShaderNodeMapping")
    m.inputs["Scale"].default_value = (2.2, 2.2, .16)
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 1.0, 3
    L.new(pos.outputs["Position"], n1.inputs["Vector"])
    L.new(pos.outputs["Position"], m.inputs["Vector"])
    L.new(m.outputs[0], n2.inputs["Vector"])

    def rng(src, a, b, c, d):
        r = N.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        for k, v in enumerate((a, b, c, d)):
            r.inputs[k + 1].default_value = v
        L.new(src, r.inputs[0])
        return r.outputs[0]

    def mth(op, a, b):
        x = N.new("ShaderNodeMath")
        x.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                x.inputs[k].default_value = v
            else:
                L.new(v, x.inputs[k])
        return x.outputs[0]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(pos.outputs["Position"], sep.inputs[0])
    drift = rng(n1.outputs["Fac"], .25, .75, .80, 1.12)
    streak = mth("MULTIPLY", rng(n2.outputs["Fac"], .52, .80, 0, .42), i.outputs["Amount"])
    foot = mth("MULTIPLY", mth("MULTIPLY", rng(sep.outputs["Z"], .95, .02, 0, .85), rng(n2.outputs["Fac"], .25, .6, .45, 1.0)), i.outputs["Amount"])
    sc = N.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    L.new(i.outputs["Color"], sc.inputs[0])
    L.new(drift, sc.inputs["Scale"])

    def mixc(a, fac, col):
        x = N.new("ShaderNodeMix")
        x.data_type = "RGBA"
        L.new(fac, x.inputs["Factor"])
        L.new(a, x.inputs["A"])
        x.inputs["B"].default_value = (*col, 1)
        return x.outputs["Result"]
    a = mixc(sc.outputs[0], streak, (.075, .066, .056))
    L.new(mixc(a, foot, (.20, .155, .105)), o.inputs["Color"])
    return g


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    if name == "glass_milk":                      # milky sheet: roof lights glow softly when the lights are on
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.16, .175, .18, 1), .30
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1, .84, .62, 1), EMIT[name]
        return m
    if "glass" in name:
        out = N["Material Output"]
        t, g, mx, lw = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeLayerWeight")
        geo, inv, cm = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMath"), N.new("ShaderNodeMix")
        cm.data_type = "RGBA"                      # tint and mirror only on the way in: the far face of the pane stays clear at every angle
        a, b_ = [i for i in cm.inputs if i.type == "RGBA"][:2]
        a.default_value, b_.default_value = {"glass": (.72, .80, .78, 1), "glass_dark": (.10, .12, .13, 1)}[name], (1, 1, 1, 1)
        L.new(geo.outputs["Backfacing"], cm.inputs[0]), L.new(next(o for o in cm.outputs if o.type == "RGBA"), t.inputs[0])
        g.inputs["Roughness"].default_value = .02
        lw.inputs[0].default_value = .22
        one = N.new("ShaderNodeMath")
        one.operation, inv.operation = "SUBTRACT", "MULTIPLY"
        one.inputs[0].default_value = 1
        L.new(geo.outputs["Backfacing"], one.inputs[1]), L.new(one.outputs[0], inv.inputs[0]), L.new(lw.outputs["Fresnel"], inv.inputs[1])
        L.new(inv.outputs[0], mx.inputs[0]), L.new(t.outputs[0], mx.inputs[1]), L.new(g.outputs[0], mx.inputs[2]), L.new(mx.outputs[0], out.inputs[0])
        N.remove(b)
        return m
    if name == "treetops":                        # forest seen from far away: crowns as bumps, haze with distance (colour set in render.mode)
        geo, v, r = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexVoronoi"), N.new("ShaderNodeValToRGB")
        v.inputs["Scale"].default_value = .24
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.034, .050, .019, 1), (.004, .007, .003, 1)
        r.color_ramp.elements[1].position = .75
        bp = N.new("ShaderNodeBump")
        bp.invert, bp.inputs["Distance"].default_value = True, 5
        cam, k, ex, hz, mx = N.new("ShaderNodeCameraData"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeEmission"), N.new("ShaderNodeMixShader")
        k.operation, k.inputs[1].default_value, ex.operation, ex.inputs[0].default_value = "MULTIPLY", -1 / 24000, "SUBTRACT", 1
        e = N.new("ShaderNodeMath")
        e.operation = "EXPONENT"
        L.new(geo.outputs["Position"], v.inputs["Vector"]), L.new(v.outputs["Distance"], r.inputs[0]), L.new(r.outputs[0], b.inputs["Base Color"])
        L.new(v.outputs["Distance"], bp.inputs["Height"]), L.new(bp.outputs[0], b.inputs["Normal"])
        L.new(cam.outputs["View Distance"], k.inputs[0]), L.new(k.outputs[0], e.inputs[0]), L.new(e.outputs[0], ex.inputs[1])
        L.new(ex.outputs[0], mx.inputs[0]), L.new(b.outputs[0], mx.inputs[1]), L.new(hz.outputs[0], mx.inputs[2]), L.new(mx.outputs[0], N["Material Output"].inputs[0])
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 1, 0
        return m
    if name in ("chainlink", "meshpanel"):
        im, uv = N.new("ShaderNodeTexImage"), N.new("ShaderNodeUVMap")
        im.image = _img(name + ".png")
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (2.5, 2.5, 1)
        L.new(uv.outputs[0], mp.inputs[0]), L.new(mp.outputs[0], im.inputs[0]), L.new(im.outputs["Alpha"], b.inputs["Alpha"])
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = ((.20, .205, .21, 1) if name == "chainlink" else (.016, .017, .019, 1)), .5, .3
        return m
    tex, tint, rough, nrm, weather, metal = MATS[name]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Specular IOR Level"].default_value = .35
    if name in EMIT:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*tint, 1), EMIT[name]
    if not tex:
        if name in LEAFY:
            inf, r = N.new("ShaderNodeObjectInfo"), N.new("ShaderNodeHueSaturation")
            r.inputs["Color"].default_value = (*tint, 1)
            mr = N.new("ShaderNodeMapRange")
            mr.inputs[3].default_value, mr.inputs[4].default_value = .62, 1.45
            L.new(inf.outputs["Random"], mr.inputs[0]), L.new(mr.outputs[0], r.inputs["Value"]), L.new(r.outputs[0], b.inputs["Base Color"])
            tr, ad = N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeMixShader")
            ad.inputs[0].default_value = .28
            L.new(r.outputs[0], tr.inputs[0]), L.new(b.outputs[0], ad.inputs[1]), L.new(tr.outputs[0], ad.inputs[2]), L.new(ad.outputs[0], N["Material Output"].inputs[0])
        else:
            b.inputs["Base Color"].default_value = (*tint, 1)
        return m
    sx, sy = TILE[tex]
    uv, mp, im = N.new("ShaderNodeUVMap"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexImage")
    mp.inputs["Scale"].default_value = (1 / sx, 1 / sy, 1)
    im.image = _img(tex + "_col.png")
    L.new(uv.outputs[0], mp.inputs[0]), L.new(mp.outputs[0], im.inputs[0])
    mul = N.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = tint
    L.new(im.outputs[0], mul.inputs[0])
    col = mul.outputs[0]
    if weather:
        w = N.new("ShaderNodeGroup")
        w.node_tree = _weather()
        w.inputs["Amount"].default_value = weather
        L.new(col, w.inputs["Color"])
        col = w.outputs[0]
    L.new(col, b.inputs["Base Color"])
    ni, nm = N.new("ShaderNodeTexImage"), N.new("ShaderNodeNormalMap")
    ni.image = _img(tex + "_nrm.png", True)
    nm.inputs["Strength"].default_value = nrm
    L.new(mp.outputs[0], ni.inputs[0]), L.new(ni.outputs[0], nm.inputs["Color"]), L.new(nm.outputs[0], b.inputs["Normal"])
    return m


def screen_mat(name, path, glow=1.6):
    """Glowing display showing a picture."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    uv, im, em = N.new("ShaderNodeUVMap"), N.new("ShaderNodeTexImage"), N.new("ShaderNodeEmission")
    im.image, im.extension = bpy.data.images.load(path, check_existing=True), "EXTEND"
    em.inputs[1].default_value = glow
    m["glow"] = glow
    L.new(uv.outputs[0], im.inputs[0]), L.new(im.outputs[0], em.inputs[0]), L.new(em.outputs[0], N["Material Output"].inputs[0])
    return m


MESHES = {}


def _board(lo, hi, sheet=False):
    """UVs for a single sawn board: the grain runs along its length and the whole board shows one plank of the texture.
    sheet = wide veneered panels get one plank too."""
    d = [b - a for a, b in zip(lo, hi)]
    thin, wide, long = sorted(range(3), key=lambda i: d[i])
    if not sheet and (d[wide] > .30 or d[long] < 2 * d[wide]):
        return lambda pts, k: None                     # a panel: keep the planks as they are
    h = int(abs(lo[0] * 31.7 + lo[1] * 17.3 + lo[2] * 57.1) * 50)
    u, v, z = (h % 8 + .5) * .2, h % 13 * .37, min(1, .17 / d[wide])

    def uv(pts, k):                                    # k = the axis the face looks along
        a, b = (wide, long) if k == thin else (thin, long) if k == wide else (wide, thin)
        return [(u + (p[a] - (lo[a] + hi[a]) / 2) * z, v + p[b]) for p in pts]
    return uv


class MB:
    """Collects faces and turns them into one mesh. UVs are in metres on each face's own plane."""

    def __init__(s):
        s.v, s.f, s.uv, s.mi, s.mats, s.M, s.clean, s.round = [], [], [], [], [], None, False, False

    def _m(s, name):
        if name not in s.mats:
            s.mats.append(name)
        return s.mats.index(name)

    def face(s, pts, m, n=None, uv=None):
        """Any flat polygon. n is a rough outward direction; the winding is fixed to match it."""
        a, b, c = pts[0], pts[1], pts[2]
        ux, uy, uz, wx, wy, wz = b[0] - a[0], b[1] - a[1], b[2] - a[2], c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l < 1e-12:
            return
        nx, ny, nz = nx / l, ny / l, nz / l
        if n is not None and nx * n[0] + ny * n[1] + nz * n[2] < 0:
            pts, nx, ny, nz = pts[::-1], -nx, -ny, -nz
            uv = uv[::-1] if uv else None
        if uv is None:
            if abs(nz) > .999:
                uv = [(p[0], p[1]) for p in pts]
            else:
                h = math.hypot(nx, ny)
                tx, ty = -ny / h, nx / h
                bx, by, bz = -nz * ty, nz * tx, h
                uv = [(p[0] * tx + p[1] * ty, p[0] * bx + p[1] * by + p[2] * bz) for p in pts]
        k = len(s.v)
        s.v.extend(pts if s.M is None else [tuple(s.M @ Vector(p)) for p in pts])
        s.f.append(tuple(range(k, k + len(pts))))
        s.uv.extend(uv)
        s.mi.append(s._m(m))

    def box(s, x0, y0, z0, x1, y1, z1, m, skip="", top=None):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        uv = _board((x0, y0, z0), (x1, y1, z1), m == "veneer") if MATS.get(m, " ")[0] == "planks" else lambda pts, k: None
        if "x" not in skip:
            q = [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]
            s.face(q, m, uv=uv(q, 0))
        if "X" not in skip:
            q = [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]
            s.face(q, m, uv=uv(q, 0))
        if "y" not in skip:
            q = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
            s.face(q, m, uv=uv(q, 1))
        if "Y" not in skip:
            q = [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]
            s.face(q, m, uv=uv(q, 1))
        if "z" not in skip:
            q = [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
            s.face(q, m, uv=uv(q, 2))
        if "Z" not in skip:
            q = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
            s.face(q, top or m, uv=None if top else uv(q, 2))

    def soft(s, x0, y0, z0, x1, y1, z1, m, r=.05, puff=0):
        """Cushion: a box with round edges, shaded smooth. puff = how far the middle of the top swells."""
        lo, hi = Vector((x0, y0, z0)), Vector((x1, y1, z1))
        r, s.round = min(r, .49 * min(hi - lo)), True

        def at(p):
            c = Vector([min(max(v, a + r), b - r) for v, a, b in zip(p, lo, hi)])
            return c + (p - c).normalized() * r
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            for sg, w in ((-1, lo[k]), (1, hi[k])):
                swell = puff if k == 2 and sg > 0 else 0
                U, V = ([lo[a], lo[a] + r] + [(lo[a] + hi[a]) / 2] * (swell > 0) + [hi[a] - r, hi[a]] for a in (i, j))
                n = Vector([sg * (a == k) for a in range(3)])
                q = [[None] * len(V) for _ in U]
                for a, u in enumerate(U):
                    for b, v in enumerate(V):
                        p = Vector((0, 0, 0))
                        p[i], p[j], p[k] = u, v, w
                        q[a][b] = at(p) + n * swell * {4: 1, 3: .4}.get(min(a, 4 - a) + min(b, 4 - b), 0)
                for a in range(len(U) - 1):
                    for b in range(len(V) - 1):
                        s.face([tuple(p) for p in (q[a][b], q[a + 1][b], q[a + 1][b + 1], q[a][b + 1])], m, n)

    def cbox(s, cx, cy, z0, w, d, h, m, **k):
        s.box(cx - w / 2, cy - d / 2, z0, cx + w / 2, cy + d / 2, z0 + h, m, **k)

    def tube(s, p, q, r, m, n=8, r2=None, caps=True):
        p, q = Vector(p), Vector(q)
        ax = q - p
        L = ax.length
        if L < 1e-6:
            return
        ax /= L
        u = ax.cross(Vector((0, 0, 1)))
        u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
        w = ax.cross(u)
        r2 = r if r2 is None else r2
        A = [2 * math.pi * i / n for i in range(n + 1)]
        ra = [tuple(p + (u * math.cos(a) + w * math.sin(a)) * r) for a in A]
        rb = [tuple(q + (u * math.cos(a) + w * math.sin(a)) * r2) for a in A]
        for i in range(n):
            mid = u * math.cos((A[i] + A[i + 1]) / 2) + w * math.sin((A[i] + A[i + 1]) / 2)
            c = 2 * math.pi * max(r, r2) / n
            uv = [(i * c, 0), ((i + 1) * c, 0), ((i + 1) * c, L), (i * c, L)]
            if r2 < 1e-6:
                s.face([ra[i], ra[i + 1], tuple(q)], m, mid, [uv[0], uv[1], (i * c + c / 2, L)])
            else:
                s.face([ra[i], ra[i + 1], rb[i + 1], rb[i]], m, mid, uv)
        if caps:
            s.face(ra[:-1], m, -ax)
            if r2 > 1e-6:
                s.face(rb[:-1], m, ax)

    def ball(s, c, r, m, n=8, k=5):
        """Round thing: a fruit, a bulb."""
        ring = [[(c[0] + r * math.sin(math.pi * j / k) * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(math.pi * j / k) * math.sin(2 * math.pi * i / n), c[2] + r * math.cos(math.pi * j / k)) for i in range(n)] for j in range(k + 1)]
        for j in range(k):
            for i in range(n):
                q = [ring[j][i], ring[j][(i + 1) % n], ring[j + 1][(i + 1) % n], ring[j + 1][i]]
                q = q[1:] if j == 0 else q[:3] if j == k - 1 else q
                s.face(q, m, Vector([sum(p[a] for p in q) / len(q) - c[a] for a in range(3)]))

    def prism(s, pts, z0, z1, m, top=None, bottom=False):
        """Upright extrusion of a flat outline."""
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if area < 0:
            pts = pts[::-1]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            s.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], m)
        s.face([(*p, z1) for p in pts], top or m, (0, 0, 1))
        if bottom:
            s.face([(*p, z0) for p in pts], m, (0, 0, -1))

    def slab(s, g, z0, z1, m, top=None, cover=True, under=None):
        """Upright extrusion of any shapely area, holes included. under = area left open below (for copings)."""
        for p in getattr(g, "geoms", [g]):
            if p.geom_type != "Polygon" or p.area < 1e-4:
                continue
            p = shapely.geometry.polygon.orient(p.simplify(.002))
            for ring in (p.exterior, *p.interiors):
                q = list(ring.coords)
                for a, b in zip(q, q[1:]):
                    s.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], m, (b[1] - a[1], a[0] - b[0], 0))
            if cover:
                s.flat(p, z1, top or m)
            if under is not None:
                s.flat(p.difference(under), z0, m, -1)

    def flat(s, g, z, m, up=1):
        """Level face of any shape."""
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and p.area > 1e-5:
                for t in shapely.constrained_delaunay_triangles(p).geoms:
                    s.face([(x, y, z) for x, y in t.exterior.coords[:3]], m, (0, 0, up))

    def profile(s, pts, a, b, m, axis="x"):
        """Extrude a side outline [(d, z)] along x (or y) from a to b, ends included."""
        P = (lambda u, d, z: (u, d, z)) if axis == "x" else (lambda u, d, z: (d, u, z))
        cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            nd, nz = q[1] - p[1], p[0] - q[0]
            if nd * ((p[0] + q[0]) / 2 - cx) + nz * ((p[1] + q[1]) / 2 - cz) < 0:
                nd, nz = -nd, -nz
            s.face([P(a, *p), P(b, *p), P(b, *q), P(a, *q)], m, P(0, nd, nz))
        d = 1 if b > a else -1
        s.face([P(a, *p) for p in pts], m, P(-d, 0, 0)), s.face([P(b, *p) for p in pts], m, P(d, 0, 0))

    def mesh(s, name, smooth=False):
        k = MESHES[name] = MESHES.get(name, 0) + 1
        me = bpy.data.meshes.new(name if k == 1 else f"{name}_{k:03d}")                # no .001
        if not s.f:
            return me
        if not s.clean:
            clean(s)
        v = np.array(s.v, np.float32)
        ln = np.array([len(f) for f in s.f], np.int32)
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.ravel())
        me.loops.add(int(ln.sum()))
        me.loops.foreach_set("vertex_index", np.arange(len(v), dtype=np.int32))
        me.polygons.add(len(ln))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(ln)[:-1]]).astype(np.int32))
        me.polygons.foreach_set("material_index", np.array(s.mi, np.int32))
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(s.uv, np.float32).ravel())
        for m in s.mats:
            me.materials.append(bpy.data.materials[m] if m.startswith("screen_") else mat(m))
        me.update(calc_edges=True)
        if smooth or s.round:                      # round things: weld the corners, keep the hard edges
            bm = bmesh.new()
            bm.from_mesh(me), bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4), bm.to_mesh(me), bm.free()
            me.shade_smooth(), me.set_sharp_from_angle(angle=math.radians(50 if s.round else 45))
        me.validate()
        return me


def clean(*mbs):
    """Take out faces that lie on top of each other, inside one builder or across several."""
    for s, q in zip(mbs, coplanar.clean([(s.v, s.f, s.uv, s.mi) for s in mbs])):
        (s.v, s.f, s.uv, s.mi), s.clean = q, True


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


COUNT = {}


def add(mesh, name, c, M=None):
    """Object with a unique plain name (no .001)."""
    COUNT[name] = COUNT.get(name, 0) + 1
    o = bpy.data.objects.new(name if COUNT[name] == 1 else f"{name}_{COUNT[name]:03d}", mesh)
    if M is not None:
        o.matrix_world = M
    c.objects.link(o)
    return o


def TR(x=0, y=0, z=0, deg=0, s=1.0):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
    return M @ Matrix.Diagonal((*(s if isinstance(s, tuple) else (s, s, s)), 1)) if s != 1.0 else M


PROTO = {}


def proto(name, fn, *a, smooth=False, **k):
    """Shared mesh: built once, then reused by every copy."""
    if name not in PROTO:
        mb = MB()
        fn(mb, *a, **k)
        PROTO[name] = mb.mesh(name, smooth)
    return PROTO[name]


LINES = []                                          # free-standing walls and fences for the site plan: (kind, frame or None for the lane's own, points)
FONTS = (os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "BarlowCondensed-ExtraBold.ttf"), "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/ariblk.ttf")


def text_mesh(name, txt, size, m, bold=True, depth=.004):
    """Flat letters standing upright, facing -y, centred on the origin."""
    if name in PROTO:
        return PROTO[name]
    cu = bpy.data.curves.new(name, "FONT")
    f = next((f for f in FONTS if os.path.exists(f)), None)
    if f:
        cu.font = bpy.data.fonts.load(f, check_existing=True)
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.resolution_u = txt, size, "CENTER", "CENTER", depth, 3
    o = bpy.data.objects.new(name, cu)
    me = bpy.data.meshes.new_from_object(o)
    bpy.data.objects.remove(o)
    me.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    me.materials.clear()
    me.materials.append(mat(m))
    me.name = name
    PROTO[name] = me
    return me


def _curve(name, loops, depth, m):
    """Flat shape from closed outlines (holes included), extruded, standing upright and facing -y."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", depth
    for lp in loops:
        sp = cu.splines.new("POLY")
        sp.points.add(len(lp) - 1)
        for q, p in zip(sp.points, lp):
            q.co = (p[0], p[1], 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu)
    me = bpy.data.meshes.new_from_object(o)
    bpy.data.objects.remove(o)
    me.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    me.materials.clear(), me.materials.append(mat(m))
    me.name = name
    return me


def _strokes():
    """Block numerals with cut corners: centre lines in a 0.60 x 1 box."""
    c, L, R, B, T, m = .13, .10, .50, .10, .90, .50
    loop = [(L + c, B), (R - c, B), (R, B + c), (R, T - c), (R - c, T), (L + c, T), (L, T - c), (L, B + c), (L + c, B)]
    return {"0": [loop], "1": [[(.36, 0), (.36, 1)], [(.36, T), (.13, T - .13)]],
            "2": [[(L, T - c - .07), (L, T - c), (L + c, T), (R - c, T), (R, T - c), (R, m + .06), (L, B + .13), (L, B), (R + .10, B)]],
            "3": [[(L, T - c - .05), (L, T - c), (L + c, T), (R - c, T), (R, T - c), (R, m + .10), (R - .10, m), (R, m - .10), (R, B + c), (R - c, B), (L + c, B), (L, B + c), (L, B + c + .05)], [(L + .12, m), (R - .10, m)]],
            "4": [[(R - .07, 0), (R - .07, 1)], [(R - .07, T), (L, .34), (L, .28), (R + .10, .28)]],
            "5": [[(R + .08, T), (L, T), (L, m + .07), (R - c, m + .07), (R, m + .07 - c), (R, B + c), (R - c, B), (L + c, B), (L, B + c), (L, B + c + .04)]],
            "6": [[(R, T - c - .04), (R, T - c), (R - c, T), (L + c, T), (L, T - c), (L, B + c), (L + c, B), (R - c, B), (R, B + c), (R, m + .06 - c), (R - c, m + .06), (L, m + .06)]],
            "7": [[(L - .10, T), (R, T), (R, T - .10), (.24, 0)]], "8": [loop, [(L, m), (R, m)]],
            "9": [[(L, B + c + .04), (L, B + c), (L + c, B), (R - c, B), (R, B + c), (R, T - c), (R - c, T), (L + c, T), (L, T - c), (L, m - .06 + c), (L + c, m - .06), (R, m - .06)]], "-": [[(.14, m), (.46, m)]]}


def numerals(name, txt, size, m="dvw_letter", depth=.012):
    """Big building numbers in the block style of the DVW signs, centred on the origin."""
    if name in PROTO:
        return PROTO[name]
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    S, x, loops = _strokes(), 0, []
    for ch in txt:
        g = unary_union([LineString(p).buffer(.10, cap_style=2, join_style=2, mitre_limit=3) for p in S[ch]]).simplify(.002)
        for q in getattr(g, "geoms", [g]):
            loops += [[(a + x, b) for a, b in r.coords[:-1]] for r in (q.exterior, *q.interiors)]
        x += .72 if ch != "1" else .60
    w = x - .12
    PROTO[name] = _curve(name, [[((a - w / 2) * size, (b - .5) * size) for a, b in lp] for lp in loops], depth, m)
    return PROTO[name]


def rng(*key):
    return random.Random("|".join(map(str, key)))
