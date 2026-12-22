"""Light, camera and Cycles settings for the pictures."""
import math
import bpy
import kit
from mathutils import Vector


def setup(w=1600, h=900, samples=96, sun_el=34, sun_az=215, sky=.09, sun=3.6, exposure=0.0):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    cy = s.cycles
    cy.device, cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = "CPU", samples, True, .04
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except TypeError as e:
        print("denoiser", e)
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 5, 3, 2, 2, 14
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.threads_mode = "AUTO"
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = "AgX - Medium High Contrast"
    except TypeError as e:
        print("look", e)
    s.view_settings.exposure = exposure
    wd = s.world or bpy.data.worlds.new("sky")
    s.world = wd
    wd.use_nodes = True
    N, L = wd.node_tree.nodes, wd.node_tree.links
    N.clear()
    t, b, o = N.new("ShaderNodeTexSky"), N.new("ShaderNodeBackground"), N.new("ShaderNodeOutputWorld")
    t.sky_type = "MULTIPLE_SCATTERING"
    t.sun_disc = False
    t.sun_elevation, t.sun_rotation = math.radians(sun_el), math.radians(sun_az)
    t.air_density, t.aerosol_density, t.ozone_density = 1.0, 1.2, 1.0
    b.inputs[1].default_value = sky
    L.new(t.outputs[0], b.inputs[0]), L.new(b.outputs[0], o.inputs[0])
    old = bpy.data.objects.get("Sun")
    if old:
        bpy.data.objects.remove(old)
    ld = bpy.data.lights.new("Sun", "SUN")
    ld.energy, ld.angle, ld.color = sun, math.radians(.6), (1, .94, .85)
    ob = bpy.data.objects.new("Sun", ld)
    a, e = math.radians(sun_az), math.radians(sun_el)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    s.collection.objects.link(ob)


def _ramp(N, stops):
    r = N.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(.5)
    for q, (p, c) in zip(e, stops):
        q.position, q.color = p, (*c, 1)
    return r


def _sunset(az, strength, clouds=1.0, glow=1.0):
    """Evening sky: slate blue overhead, orange low towards the sun, broken cloud lit from below."""
    wd = bpy.context.scene.world
    N, L = wd.node_tree.nodes, wd.node_tree.links
    N.clear()

    def m(op, a, b=None, c=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                L.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]

    def mix(f, a, b, kind="MIX"):
        n = N.new("ShaderNodeMix")
        n.data_type, n.blend_type, n.clamp_factor = "RGBA", kind, True
        A, B = [i for i in n.inputs if i.type == "RGBA"][:2]
        for s_, v in ((n.inputs[0], f), (A, a), (B, b)):
            L.new(v, s_) if hasattr(v, "links") else setattr(s_, "default_value", v if s_ is n.inputs[0] else (*v, 1))
        return next(o for o in n.outputs if o.type == "RGBA")

    def smooth(x, a, b):
        n = N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        L.new(x, n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value = a, b
        return n.outputs[0]
    tc, sp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sp.inputs[0])
    x, y, z = sp.outputs
    a = math.radians(az)
    sx, sy = math.sin(a), math.cos(a)
    to = m("MULTIPLY_ADD", m("ADD", m("MULTIPLY", x, sx), m("MULTIPLY", y, sy)), .5, .5)          # 1 towards the sun
    base = _ramp(N, [(0, (.80, .30, .115)), (.035, (.70, .29, .15)), (.10, (.42, .245, .205)), (.22, (.215, .195, .235)), (.45, (.125, .140, .195)), (1, (.070, .088, .145))])
    L.new(z, base.inputs[0])
    away = _ramp(N, [(0, (.165, .150, .185)), (.10, (.150, .148, .195)), (.35, (.105, .120, .175)), (1, (.066, .084, .140))])
    L.new(z, away.inputs[0])
    sky = mix(smooth(to, .18, .92), away.outputs[0], base.outputs[0])
    # clouds on a flat layer overhead
    up = m("ADD", m("MAXIMUM", z, 0), .10)

    def layer(ox, oy):
        cb, n = N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeTexNoise")
        u, v = m("ADD", m("DIVIDE", x, up), ox), m("ADD", m("DIVIDE", y, up), oy)
        ca, sa = sx, sy                              # long streaks across the sun direction
        L.new(m("MULTIPLY", m("ADD", m("MULTIPLY", u, ca), m("MULTIPLY", v, sa)), .85), cb.inputs[0]), L.new(m("MULTIPLY", m("SUBTRACT", m("MULTIPLY", u, sa), m("MULTIPLY", v, ca)), .42), cb.inputs[1])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = .95, 9, .60, .35
        L.new(cb.outputs[0], n.inputs["Vector"])
        return n.outputs[0]
    p, q = layer(3.7, 1.9), layer(3.7 + sx * .16, 1.9 + sy * .16)
    cover = m("MULTIPLY", m("MULTIPLY", smooth(p, .47, .64), smooth(z, .012, .07)), clouds)
    lit = m("MULTIPLY_ADD", m("SUBTRACT", p, q), 5.0, .42, clamp=True)
    warm = mix(smooth(z, .05, .55), (1.05, .36, .13), (.46, .25, .20))
    shade = mix(smooth(to, .3, 1.0), (.090, .092, .125), (.150, .115, .125))
    cl = mix(m("MULTIPLY", lit, smooth(to, .05, .85)), shade, warm)
    sky = mix(cover, sky, cl)
    halo = m("MULTIPLY", m("POWER", m("MAXIMUM", to, 0), 26), smooth(z, .30, .0))
    sky = mix(m("MULTIPLY", halo, .8 * glow), sky, (1.5, .62, .22))
    sky = mix(smooth(z, .0, -.02), sky, (.020, .020, .024))
    b, o = N.new("ShaderNodeBackground"), N.new("ShaderNodeOutputWorld")
    lp = N.new("ShaderNodeLightPath")                # the visible sky stays rich while the ground gets enough light to read
    L.new(m("MULTIPLY", m("SUBTRACT", 1.9, m("MULTIPLY", lp.outputs["Is Camera Ray"], .9)), strength), b.inputs[1])
    L.new(sky, b.inputs[0]), L.new(b.outputs[0], o.inputs[0])


MODES = {   # sun height, sun direction, sky, sun, exposure, light lines
    "day": dict(sun_el=36, sun_az=215, sky=.13, sun=7.5, exposure=.62, lights=.35, sun_col=(1, .92, .80), haze=(.42, .50, .60)),
    "dusk": dict(sun_el=3.0, sun_az=262, sky=1.55, sun=.55, exposure=1.15, lights=1.7, sun_col=(1, .45, .20), clouds=1.0),
    "inside": dict(sun_el=3.0, sun_az=262, sky=1.2, sun=.4, exposure=.75, lights=2.4, rooms=.08, sun_col=(1, .45, .20), clouds=1.0),
    "night": dict(sun_el=-6, sun_az=262, sky=.5, sun=.0, exposure=1.6, lights=1.0, sun_col=(.6, .7, 1)),
}


def mode(name, w=1600, h=900, samples=96, az=None, **k):
    """Light the scene for day, dusk or night."""
    m = {**MODES[name], **k}
    if az is not None:
        m["sun_az"] = az
    setup(w, h, samples, m["sun_el"], m["sun_az"], m["sky"], m["sun"], m["exposure"])
    if name in ("dusk", "inside"):
        _sunset(m["sun_az"], m["sky"], m["clouds"])
    v = bpy.context.scene.view_settings                # a camera indoors is set to the lamps, so white looks white
    v.use_white_balance, v.white_balance_temperature = name == "inside", m.get("kelvin", 4300)
    bpy.data.objects["Sun"].data.color = m["sun_col"]
    t = bpy.data.materials.get("treetops")
    if t:
        t.node_tree.nodes["Emission"].inputs[0].default_value = (*m.get("haze", (.150, .115, .125)), 1)
    kit.set_lights(m["lights"], m.get("rooms", 1.0))


def camera(pos, look, lens=28, name="cam"):
    s = bpy.context.scene
    cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    cd.lens, cd.clip_start, cd.clip_end = lens, .05, 12000          # the last hills stand up to 8 km away
    c = bpy.data.objects.get(name)
    if not c:
        c = bpy.data.objects.new(name, cd)
        s.collection.objects.link(c)
    c.location = pos
    c.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    s.camera = c
    return c


def shoot(path):
    s = bpy.context.scene
    s.render.image_settings.file_format = "PNG" if path.endswith("png") else "JPEG"
    s.render.image_settings.quality = 92
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
