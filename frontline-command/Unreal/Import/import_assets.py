"""Imports the exported models, textures and sounds and builds the materials. Runs inside Unreal:
UnrealEditor-Cmd FrontlineCommand.uproject -ExecutePythonScript=Import/import_assets.py -nullrhi"""
import glob, os, re, sys
import unreal as u
SRC = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), 'Import'); SND = os.path.join(SRC, '..', '..', 'Art', 'sounds'); G = '/Game/FL/'
EA, ME, TOOLS = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(); fails = []
def note(m): u.log('FLIMPORT ' + m)
def stem(f): return os.path.splitext(os.path.basename(f))[0]
def run(files, dest, setup=None):
    tasks = []
    for f in files:
        t = u.AssetImportTask(); t.filename = f; t.destination_path = dest; t.destination_name = stem(f); t.automated = True; t.replace_existing = True; t.save = False
        if setup: setup(t)
        tasks.append(t)
    TOOLS.import_asset_tasks(tasks)
    for f in files:
        if not EA.does_asset_exist(dest + '/' + stem(f)): fails.append(f'{stem(f)} did not import')
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
tex = sorted(glob.glob(SRC + '/Textures/*.*')); run(tex, G + 'Textures'); note(f'{len(tex)} textures')
for f in tex:
    n = stem(f); t = EA.load_asset(G + 'Textures/' + n)
    if not t: continue
    if n.endswith('_N'): t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP)
    elif n.endswith('_M'): t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS)
    elif n.endswith('_Tint'): t.set_editor_property('srgb', False)
    if n.startswith('T_Pyro_'): t.set_editor_property('never_stream', True); t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS); t.set_editor_property('address_x', u.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
    if f.endswith('.png'): t.set_editor_property('address_x', u.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
def fbx(t):
    o = u.FbxImportUI(); o.set_editor_property('import_mesh', True); o.set_editor_property('import_as_skeletal', False); o.set_editor_property('import_materials', False); o.set_editor_property('import_textures', False); o.set_editor_property('automated_import_should_detect_type', False); o.set_editor_property('mesh_type_to_import', u.FBXImportType.FBXIT_STATIC_MESH)
    d = o.static_mesh_import_data; d.set_editor_property('combine_meshes', True); d.set_editor_property('auto_generate_collision', False); d.set_editor_property('generate_lightmap_u_vs', False); d.set_editor_property('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); t.options = o; t.factory = u.FbxFactory()
def body(t):
    """A soldier with a skeleton. The game itself moves the bones, so no animation is brought in."""
    o = u.FbxImportUI(); [o.set_editor_property(k, v) for k, v in dict(import_mesh=True, import_as_skeletal=True, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False, automated_import_should_detect_type=False, mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH).items()]
    o.skeletal_mesh_import_data.set_editor_property('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); t.options = o; t.factory = u.FbxFactory()
fb = sorted(glob.glob(SRC + '/Meshes/SM_*.fbx')); run(fb, G + 'Meshes', fbx); note(f'{len(fb)} models')
men = sorted(glob.glob(SRC + '/Meshes/SK_*.fbx')); run(men, G + 'Meshes', body); note(f'{len(men)} soldiers')
# A box that runs from 0 to 1, 2 and 3 along Blender's axes proves scale and handedness came through
ax = EA.load_asset(G + 'Meshes/SM_Axis')
if ax:
    b = ax.get_bounding_box(); got = [round(v) for p in (b.min, b.max) for v in (p.x, p.y, p.z)]
    if any(abs(a - c) > 2 for a, c in zip(got, [0, -200, 0, 100, 0, 300])): fails.append(f'model axes or scale are wrong: got {got}, expected [0, -200, 0, 100, 0, 300]')
wavs = sorted(glob.glob(SND + '/*.wav')); run(wavs, G + 'Sounds'); note(f'{len(wavs)} sounds')
songs = sorted(glob.glob(SND + '/../music/*.ogg')); run(songs, G + 'Sounds'); note(f'{len(songs)} music tracks')
for f in songs:
    s = EA.load_asset(G + 'Sounds/' + stem(f))
    if s: s.set_editor_property('looping', True); s.set_editor_property('virtualization_mode', u.VirtualizationMode.PLAY_WHEN_SILENT)   # keeps its place while turned off

def material(name, blend=None, unlit=False, two=False):
    p = G + 'Materials/' + name
    if EA.does_asset_exist(p): EA.delete_asset(p)
    m = TOOLS.create_asset(name, G + 'Materials', u.Material, u.MaterialFactoryNew())
    if blend: m.set_editor_property('blend_mode', blend)
    if unlit: m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('two_sided', two); return m
def node(m, cls, x, y, **k):
    e = ME.create_material_expression(m, cls, x, y); [e.set_editor_property(a, v) for a, v in k.items()]; return e
def texp(m, name, default, y, kind=None):
    k = dict(parameter_name=name, texture=EA.load_asset(G + 'Textures/' + default))
    if kind: k['sampler_type'] = kind
    return node(m, u.MaterialExpressionTextureSampleParameter2D, -700, y, **k)
def mul(m, a, ao, b, bo, x, y): e = node(m, u.MaterialExpressionMultiply, x, y); ME.connect_material_expressions(a, ao, e, 'A'); ME.connect_material_expressions(b, bo, e, 'B'); return e
def scalar(m, n, v, y): return node(m, u.MaterialExpressionScalarParameter, -700, y, parameter_name=n, default_value=v)
def colour(m, n, v, y): return node(m, u.MaterialExpressionVectorParameter, -700, y, parameter_name=n, default_value=u.LinearColor(*v))
P, ST = u.MaterialProperty, u.MaterialSamplerType
def done(m, inst=False):
    if inst: ME.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); ME.set_material_usage(m, u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    ME.recompile_material(m); EA.save_loaded_asset(m); return m
def lerp(m, a, ao, b, bo, f, fo, x, y): e = node(m, u.MaterialExpressionLinearInterpolate, x, y); ME.connect_material_expressions(a, ao, e, 'A'); ME.connect_material_expressions(b, bo, e, 'B'); ME.connect_material_expressions(f, fo, e, 'Alpha'); return e
def fixed(m, cls, a, ao, v, x, y): e = node(m, cls, x, y, const_b=v); ME.connect_material_expressions(a, ao, e, 'A'); return e   # a, with a plain number as the other side
def baked(name, two):
    m = material(name, two=two); bc = texp(m, 'BC', 'T_Plate_BC', -400); mk = texp(m, 'Masks', 'T_Plate_M', 0, ST.SAMPLERTYPE_MASKS); n = texp(m, 'Normal', 'T_Plate_N', 400, ST.SAMPLERTYPE_NORMAL)
    burnt = texp(m, 'Burnt', 'T_Burnt_BC', -900); ME.connect_material_expressions(mul(m, node(m, u.MaterialExpressionTextureCoordinate, -1200, -900), '', scalar(m, 'BurntTile', 3., -1100), '', -1000, -900), '', burnt, 'UVs'); char = scalar(m, 'Char', 0., 1100)
    soot = lerp(m, bc, 'RGB', burnt, 'RGB', char, '', -350, -400)   # Char 1 = burnt out: soot, bare rust and ash where the paint was
    # life-size scratches and wear over the baked paint, so close-ups stay sharp. DetailTile is how often they repeat across the model's picture, Detail how strong they are
    uv = node(m, u.MaterialExpressionTextureCoordinate, -1200, 1300); at = mul(m, uv, '', scalar(m, 'DetailTile', 8., 1300), '', -1000, 1300); dm = texp(m, 'DetailMask', 'T_Detail_M', 1450, ST.SAMPLERTYPE_MASKS); dn = texp(m, 'DetailNormal', 'T_Detail_N', 1750, ST.SAMPLERTYPE_NORMAL); [ME.connect_material_expressions(at, '', q, 'UVs') for q in (dm, dn)]; amt = scalar(m, 'Detail', 0., 2050)
    add = lambda a, ao, b, bo, x, y: (lambda e: (ME.connect_material_expressions(a, ao, e, 'A'), ME.connect_material_expressions(b, bo, e, 'B'), e)[2])(node(m, u.MaterialExpressionAdd, x, y)); times = lambda a, ao, v, x, y: fixed(m, u.MaterialExpressionMultiply, a, ao, v, x, y); plus = lambda a, ao, v, x, y: fixed(m, u.MaterialExpressionAdd, a, ao, v, x, y)
    f = plus(mul(m, plus(add(times(dm, 'R', .9, -450, 1400), '', times(dm, 'G', .45, -450, 1500), '', -300, 1450), '', -.675, -200, 1450), '', amt, '', -100, 1450), '', 1., 0, 1450); rough = add(mk, 'G', mul(m, plus(times(dm, 'G', -.22, -300, 1600), '', .11, -200, 1600), '', amt, '', -100, 1600), '', 0, 1600)
    bend = mul(m, mul(m, dn, 'RGB', node(m, u.MaterialExpressionConstant3Vector, -450, 1900, constant=u.LinearColor(.6, .6, 0, 0)), '', -300, 1800), '', amt, '', -150, 1800)
    ME.connect_material_property(mul(m, mul(m, soot, '', f, '', 100, -400), '', scalar(m, 'Gain', 1., 2350), '', 250, -400), '', P.MP_BASE_COLOR); ME.connect_material_property(lerp(m, rough, '', node(m, u.MaterialExpressionConstant, 60, 1750, r=.94), '', char, '', 200, 1600), '', P.MP_ROUGHNESS); ME.connect_material_property(lerp(m, mk, 'B', node(m, u.MaterialExpressionConstant, 60, 1200, r=0.), '', char, '', 200, 1200), '', P.MP_METALLIC); ME.connect_material_property(add(n, 'RGB', bend, '', 50, 400), '', P.MP_NORMAL)
    ME.connect_material_property(scalar(m, 'Shine', .5, 2200), '', P.MP_SPECULAR); ME.connect_material_property(mul(m, mul(m, bc, 'RGB', mk, 'R', -350, -200), '', scalar(m, 'Glow', 12., 700), '', -150, -200), '', P.MP_EMISSIVE_COLOR); return done(m, True)
def baked_flat(name):   # no normal map, for grass and wire
    m = material(name, two=True); bc = texp(m, 'BC', 'T_Plate_BC', -400); mk = texp(m, 'Masks', 'T_Plate_M', 0, ST.SAMPLERTYPE_MASKS); ME.connect_material_property(bc, 'RGB', P.MP_BASE_COLOR); ME.connect_material_property(mk, 'G', P.MP_ROUGHNESS); ME.connect_material_property(mk, 'B', P.MP_METALLIC); ME.connect_material_property(scalar(m, 'Shine', .15, 700), '', P.MP_SPECULAR); return done(m, True)
GAIN = [(q.split()[0], float(q.split()[1])) for q in open(os.path.join(SRC, 'gain.txt')) if q.strip() and not q.startswith('#')]
solid, thin, flat = baked('M_Baked', False), baked('M_BakedTwoSided', True), baked_flat('M_BakedFlat')
m = material('M_Face'); t = texp(m, 'Face', 'T_CardBack', -200); d = colour(m, 'Tint', (1, 1, 1, 1), 200); b = mul(m, t, 'RGB', d, '', -350, 0); ME.connect_material_property(b, '', P.MP_BASE_COLOR); ME.connect_material_property(mul(m, b, '', scalar(m, 'Lift', .16, 500), '', -150, 200), '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(scalar(m, 'Rough', .9, 650), '', P.MP_ROUGHNESS); ME.connect_material_property(scalar(m, 'Shine', 0., 800), '', P.MP_SPECULAR); done(m)   # no shine, or the low sun washes the photos out
# the photographed sky, lit by itself. Marked as sky, so the light from above follows it too
t = EA.load_asset(G + 'Textures/T_Sky')
if t: t.set_editor_property('address_y', u.TextureAddress.TA_CLAMP); t.set_editor_property('mip_gen_settings', u.TextureMipGenSettings.TMGS_NO_MIPMAPS); t.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_SKYBOX)
m = material('M_Sky', unlit=True, two=True); m.set_editor_property('is_sky', True); t = texp(m, 'Sky', 'T_Sky', 0); ME.connect_material_property(mul(m, t, 'RGB', scalar(m, 'Bright', 1., 300), '', -300, 0), '', P.MP_EMISSIVE_COLOR); done(m)
# the plain turns into the colour of the haze by itself as it nears the horizon, so it meets the lowest part of the sky without a line
m = material('M_Horizon'); far = node(m, u.MaterialExpressionSaturate, -300, 700); ME.connect_material_expressions(fixed(m, u.MaterialExpressionMultiply, fixed(m, u.MaterialExpressionSubtract, node(m, u.MaterialExpressionPixelDepth, -900, 700), '', 6000., -700, 700), '', 1 / 26000., -500, 700), '', far, ''); black = node(m, u.MaterialExpressionConstant3Vector, -500, 900, constant=u.LinearColor(0, 0, 0, 0))
ME.connect_material_property(lerp(m, colour(m, 'Color', (.075, .068, .030, 1), 0), '', black, '', far, '', -150, 0), '', P.MP_BASE_COLOR); ME.connect_material_property(lerp(m, black, '', colour(m, 'Haze', (.335, .345, .350, 1), 1100), '', far, '', -150, 900), '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(scalar(m, 'Rough', 1., 300), '', P.MP_ROUGHNESS); ME.connect_material_property(scalar(m, 'Shine', 0., 450), '', P.MP_SPECULAR); done(m)
m = material('M_Number', u.BlendMode.BLEND_MASKED); uv = node(m, u.MaterialExpressionTextureCoordinate, -1200, 0, u_tiling=.125, v_tiling=.25); off = node(m, u.MaterialExpressionVectorParameter, -1200, 200, parameter_name='UVOff', default_value=u.LinearColor(0, 0, 0, 0)); mask = node(m, u.MaterialExpressionComponentMask, -1050, 200, r=True, g=True, b=False, a=False); ME.connect_material_expressions(off, '', mask, '')
add = node(m, u.MaterialExpressionAdd, -900, 0); ME.connect_material_expressions(uv, '', add, 'A'); ME.connect_material_expressions(mask, '', add, 'B'); t = texp(m, 'Numbers', 'T_Numbers', 0); ME.connect_material_expressions(add, '', t, 'UVs'); c = colour(m, 'Color', (.88, .80, .62, 1), 300)
ME.connect_material_property(c, '', P.MP_BASE_COLOR); ME.connect_material_property(mul(m, c, '', scalar(m, 'Lift', .45, 500), '', -300, 300), '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(t, 'A', P.MP_OPACITY_MASK); done(m)
m = material('M_Sprite', u.BlendMode.BLEND_TRANSLUCENT, True, True); t = texp(m, 'Sprite', 'T_Glow', 0); c = colour(m, 'Color', (1, 1, 1, 1), 300); ME.connect_material_property(mul(m, t, 'RGB', c, '', -350, 0), '', P.MP_EMISSIVE_COLOR); fade = node(m, u.MaterialExpressionDepthFade, -350, 500, fade_distance_default=18.); ME.connect_material_property(mul(m, mul(m, t, 'A', c, 'A', -350, 300), '', fade, '', -150, 300), '', P.MP_OPACITY); done(m)
m = material('M_Flat', u.BlendMode.BLEND_TRANSLUCENT, True, True); c = colour(m, 'Color', (1, 1, 1, .5), 0); ME.connect_material_property(c, '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(c, 'A', P.MP_OPACITY); done(m)
def canopy():
    """Cockpit glass: clear when looked through, mirror-like at a glancing angle."""
    m = material('M_Canopy', u.BlendMode.BLEND_TRANSLUCENT, False, True); m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    ME.connect_material_property(colour(m, 'Tint', (.012, .013, .011, 1), 0), '', P.MP_BASE_COLOR); ME.connect_material_property(scalar(m, 'Rough', .04, 200), '', P.MP_ROUGHNESS); ME.connect_material_property(scalar(m, 'Spec', .9, 300), '', P.MP_SPECULAR)
    ME.connect_material_property(node(m, u.MaterialExpressionFresnel, -350, 450, exponent=2.5, base_reflect_fraction=.48), '', P.MP_OPACITY); return done(m)
canopy()
def ground():
    """Three scanned surfaces tiled over the ground. The mask says where turf (R), puddles (G) and stones (B) go, and the surfaces' own light and dark decide the exact edge."""
    m = material('M_Ground'); mask = texp(m, 'Mask', 'T_GroundNear_M', -1400, ST.SAMPLERTYPE_MASKS); tint = texp(m, 'Tint', 'T_GroundNear_Tint', -1150, ST.SAMPLERTYPE_LINEAR_COLOR); tile = colour(m, 'Tiles', (24, 15, 0, 0), -1650)
    rg = node(m, u.MaterialExpressionComponentMask, -1150, -1500, r=True, g=True, b=False, a=False); ME.connect_material_expressions(tile, '', rg, ''); uv = mul(m, node(m, u.MaterialExpressionTextureCoordinate, -1150, -1650), '', rg, '', -950, -1600); T = {}
    for i, n in enumerate(('Soil', 'Turf', 'Stones')):
        for j, (s, k) in enumerate((('BC', None), ('N', ST.SAMPLERTYPE_NORMAL), ('M', ST.SAMPLERTYPE_MASKS))): T[n, s] = e = texp(m, f'{n} {s}', f'T_{n}_{s}', -800 + i * 750 + j * 250, k); e.set_editor_property('sampler_source', u.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS); ME.connect_material_expressions(uv, '', e, 'UVs')
    ADD, SUB, MUL = u.MaterialExpressionAdd, u.MaterialExpressionSubtract, u.MaterialExpressionMultiply
    def edge(channel, a, ab, b, bb, k, y):   # clamp(mask * a - b + surface * k)
        e = node(m, ADD, -150, y); ME.connect_material_expressions(fixed(m, SUB, fixed(m, MUL, mask, channel, ab, -450, y), '', bb, -300, y), '', e, 'A'); ME.connect_material_expressions(fixed(m, MUL, a, b, k, -300, y + 120), '', e, 'B'); s = node(m, u.MaterialExpressionSaturate, 0, y); ME.connect_material_expressions(e, '', s, ''); return s
    # far away the scans fade to their average colour, or their repeats show as rows of dots on the hills
    far = node(m, u.MaterialExpressionSaturate, -100, 2300); ME.connect_material_expressions(fixed(m, MUL, fixed(m, SUB, node(m, u.MaterialExpressionPixelDepth, -500, 2300), '', 1800., -350, 2300), '', 1 / 4500., -220, 2300), '', far, '')
    MEAN = dict(Soil=(.112, .069, .032), Turf=(.106, .0955, .028), Stones=(.092, .063, .032)); full, green = {}, {}
    for i, (n, c) in enumerate(MEAN.items()):
        full[n] = lerp(m, T[n, 'BC'], 'RGB', node(m, u.MaterialExpressionConstant3Vector, -300, 2450 + i * 200, constant=u.LinearColor(*c, 0)), '', far, '', -100, 2450 + i * 200)
        green[n] = lerp(m, T[n, 'BC'], 'G', node(m, u.MaterialExpressionConstant, -300, 2550 + i * 200, r=c[1]), '', far, '', -100, 2550 + i * 200)
    diff = node(m, SUB, -450, -1000); ME.connect_material_expressions(green['Turf'], '', diff, 'A'); ME.connect_material_expressions(fixed(m, MUL, green['Soil'], '', 2., -600, -1000), '', diff, 'B')
    g, r = edge('R', diff, 2.4, '', .75, 2.5, -1200), edge('B', green['Stones'], 2.2, '', .96, 3., -900)
    def three(s, y, out='RGB'): return lerp(m, lerp(m, T['Soil', s], out, T['Turf', s], out, g, '', 200, y), '', T['Stones', s], out, r, '', 380, y)
    col = mul(m, lerp(m, lerp(m, full['Soil'], '', full['Turf'], '', g, '', 200, -600), '', full['Stones'], '', r, '', 380, -600), '', fixed(m, MUL, tint, 'RGB', 2., 200, -1150), '', 560, -600); wet = colour(m, 'Wet', (.38, .36, .34, 1), 1700)
    ME.connect_material_property(lerp(m, col, '', mul(m, col, '', wet, '', 700, -400), '', mask, 'G', 880, -600), '', P.MP_BASE_COLOR); ME.connect_material_property(lerp(m, three('M', 200, 'G'), '', scalar(m, 'WetRough', .22, 1900), '', mask, 'G', 880, 200), '', P.MP_ROUGHNESS)
    flat_n = node(m, u.MaterialExpressionConstant3Vector, 560, 900, constant=u.LinearColor(0, 0, 1, 0)); ME.connect_material_property(lerp(m, three('N', 700), '', flat_n, '', mask, 'G', 880, 700), '', P.MP_NORMAL)
    ME.connect_material_property(lerp(m, scalar(m, 'Shine', .10, 2100), '', node(m, u.MaterialExpressionConstant, 700, 1100, r=.22), '', mask, 'G', 880, 1100), '', P.MP_SPECULAR); return done(m)   # dry earth hardly shines; with the usual shine it looked like snow against the sun
gm = ground()
def instance(name, parent, **tx):
    p = G + 'Materials/MI_' + name
    if EA.does_asset_exist(p): EA.delete_asset(p)
    i = TOOLS.create_asset('MI_' + name, G + 'Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i, parent); [ME.set_material_instance_texture_parameter_value(i, k, EA.load_asset(G + f'Textures/T_{v}')) for k, v in tx.items()]; ME.update_material_instance(i); return i
def wear(names, i):
    for q in names:
        if EA.does_asset_exist(G + 'Meshes/SM_' + q): EA.load_asset(G + 'Meshes/SM_' + q).set_material(0, i)
        else: fails.append(f'model {q} is missing')
def code(m, name, file, kind, ins, x, y):
    """A piece of shader code from Import/Shaders, with its named inputs."""
    e = node(m, u.MaterialExpressionCustom, x, y, code=open(os.path.join(SRC, 'Shaders', file)).read(), output_type=kind, description=name); L = []
    for k in ins: q = u.CustomInput(); q.set_editor_property('input_name', k); L.append(q)
    e.set_editor_property('inputs', L)
    for k, v in ins.items(): ME.connect_material_expressions(v, '', e, k)
    return e
def leaf():
    """Leaves and far-off trees: pictures cut out along their edges, which the sun shines through from behind. No two trees are quite the same green.
    Near: closer to the camera than this nothing is drawn, for the lighter trees that take over from the full ones at that distance."""
    link = ME.connect_material_expressions; m = material('M_Leaf', u.BlendMode.BLEND_MASKED, two=True); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE); m.set_editor_property('opacity_mask_clip_value', .36); t = texp(m, 'BC', 'T_Wood_BC', -300)
    kind = lerp(m, node(m, u.MaterialExpressionConstant3Vector, -900, -700, constant=u.LinearColor(.72, .82, .60, 0)), '', node(m, u.MaterialExpressionConstant3Vector, -900, -550, constant=u.LinearColor(1.22, 1.08, .72, 0)), '', node(m, u.MaterialExpressionPerInstanceRandom, -900, -400), '', -650, -600)
    g = mul(m, mul(m, t, 'RGB', kind, '', -450, -300), '', scalar(m, 'Gain', 1., 100), '', -350, -200)
    away = node(m, u.MaterialExpressionDistance, -650, 900); link(node(m, u.MaterialExpressionWorldPosition, -900, 850), '', away, 'A'); link(node(m, u.MaterialExpressionCameraPositionWS, -900, 1000), '', away, 'B'); gap = node(m, u.MaterialExpressionSubtract, -500, 900); link(away, '', gap, 'A'); link(scalar(m, 'Near', 0., 1150), '', gap, 'B'); far = node(m, u.MaterialExpressionSaturate, -250, 900); link(gap, '', far, '')
    ME.connect_material_property(g, '', P.MP_BASE_COLOR); ME.connect_material_property(mul(m, g, '', colour(m, 'Through', (.55, .60, .30, 1), 300), '', -200, 200), '', P.MP_SUBSURFACE_COLOR); ME.connect_material_property(mul(m, t, 'A', far, '', -100, 700), '', P.MP_OPACITY_MASK); ME.connect_material_property(scalar(m, 'Rough', .85, 500), '', P.MP_ROUGHNESS); ME.connect_material_property(scalar(m, 'Shine', .15, 650), '', P.MP_SPECULAR); m = done(m, True)
    far = instance('Wood', m, BC='Wood_BC'); ME.set_material_instance_scalar_parameter_value(far, 'Gain', .50); ME.set_material_instance_vector_parameter_value(far, 'Through', u.LinearColor(.26, .30, .12, 1)); ME.update_material_instance(far); wear([f'Wood_{k}' for k in range(4)], far); wear(['OakLeaf', 'OakLeafMid'], instance('OakLeaf', m, BC='OakLeaf_BC')); wear(['AshLeaf', 'AshLeafMid', 'HedgeLeaf', 'HedgeLeafMid'], instance('AshLeaf', m, BC='AshLeaf_BC'))
leaf()
def country():
    """The life-size battlefield. Painted masks choose between seven scanned surfaces, tiled by where they lie in the world and seen at two sizes so that no pattern repeats. Land.usf mixes the colours (and, fourth, how wet it is), LandNormal.usf the relief."""
    m = material('M_Land'); m.set_editor_property('tangent_space_normal', False); tx = {}; C, N, K = u.CustomMaterialOutputType.CMOT_FLOAT4, u.CustomMaterialOutputType.CMOT_FLOAT3, ST.SAMPLERTYPE_MASKS
    def obj(name, t, kind, y): tx[name] = node(m, u.MaterialExpressionTextureObjectParameter, -1300, y, parameter_name=name, texture=EA.load_asset(G + 'Textures/T_' + t), sampler_type=kind); return tx[name]
    y = 0
    for n, t, k in [('MaskA', 'LandA_M', K), ('MaskB', 'LandB_M', K), ('Tint', 'Land_Tint', ST.SAMPLERTYPE_LINEAR_COLOR), ('Grain', 'Grain_M', K)] + [(q, q + '_BC', ST.SAMPLERTYPE_COLOR) for q in ('Turf', 'Meadow', 'Leaves', 'Plough', 'Soil', 'Rock', 'Gravel')] + [(q + 'N', q + '_N', ST.SAMPLERTYPE_NORMAL) for q in ('Turf', 'Leaves', 'Plough', 'Soil', 'Rock', 'Gravel')]: obj(n, t, k, y); y += 220
    at, uv, away, up = node(m, u.MaterialExpressionWorldPosition, -1300, -800), node(m, u.MaterialExpressionTextureCoordinate, -1300, -650), node(m, u.MaterialExpressionPixelDepth, -1300, -500), node(m, u.MaterialExpressionVertexNormalWS, -1300, -350); base = dict(At=at, Uv=uv, Away=away)
    c = code(m, 'Land', 'Land.usf', C, {**base, **{k: v for k, v in tx.items() if not (k.endswith('N'))}}, -700, 0); n = code(m, 'LandNormal', 'LandNormal.usf', N, {**base, 'Up': up, 'MaskA': tx['MaskA'], 'MaskB': tx['MaskB'], **{k: v for k, v in tx.items() if k.endswith('N')}}, -700, 1500)
    rgb = node(m, u.MaterialExpressionComponentMask, -400, 0, r=True, g=True, b=True, a=False); wet = node(m, u.MaterialExpressionComponentMask, -400, 200, r=False, g=False, b=False, a=True); [ME.connect_material_expressions(c, '', q, '') for q in (rgb, wet)]; one = lambda v, y: node(m, u.MaterialExpressionConstant, -400, y, r=v)
    ME.connect_material_property(rgb, '', P.MP_BASE_COLOR); ME.connect_material_property(lerp(m, one(.92, 400), '', one(.24, 500), '', wet, '', -150, 400), '', P.MP_ROUGHNESS); ME.connect_material_property(lerp(m, scalar(m, 'Shine', .035, 700), '', one(.14, 800), '', wet, '', -150, 700), '', P.MP_SPECULAR); ME.connect_material_property(n, '', P.MP_NORMAL); done(m)
    wear([f'Land_{k:02d}' for k in range(36)], instance('Land', m)); wear(['LandFar'], instance('LandFar', m, MaskA='LandFarA_M', MaskB='LandFarB_M', Tint='LandFar_Tint'))
    m = material('M_River'); m.set_editor_property('tangent_space_normal', False); w = code(m, 'Water', 'Water.usf', N, dict(At=node(m, u.MaterialExpressionWorldPosition, -900, 0), Away=node(m, u.MaterialExpressionPixelDepth, -900, 150), T=node(m, u.MaterialExpressionTime, -900, 300)), -500, 100)
    ME.connect_material_property(colour(m, 'Water', (.018, .026, .022, 1), -300), '', P.MP_BASE_COLOR); ME.connect_material_property(scalar(m, 'Rough', .07, 500), '', P.MP_ROUGHNESS); ME.connect_material_property(w, '', P.MP_NORMAL); wear(['River'], done(m))
country()
def pyro():
    """Simulated fire and smoke (Tools/make_pyro.py). SideA and SideB are two neighbouring pictures of the _A sheet: light from the right (R), left (G) and above (B). HeatA and HeatB are the _B sheet: light from the camera's side (R), heat (G), solidity (B).
    Cells holds the corners of the two pictures and Mix blends them. SunFrom and SkyFrom say how much light comes from each of the four sides. Smoke covers what is behind it and fire adds to it, so the blend is alpha composite."""
    m = material('M_Pyro', u.BlendMode.BLEND_ALPHA_COMPOSITE, True, True); link = ME.connect_material_expressions; MUL, ADD = u.MaterialExpressionMultiply, u.MaterialExpressionAdd
    def both(cls, a, ao, b, bo, x, y): e = node(m, cls, x, y); link(a, ao, e, 'A'); link(b, bo, e, 'B'); return e
    uv = node(m, u.MaterialExpressionTextureCoordinate, -1700, 0, u_tiling=.125, v_tiling=.125); c = colour(m, 'Cells', (0, 0, .125, 0), 1400); mix = scalar(m, 'Mix', 0., 1550); at = [both(ADD, uv, '', both(u.MaterialExpressionAppendVector, c, q[0], c, q[1], -1500, 200 + i * 300), '', -1300, i * 300) for i, q in enumerate(('RG', 'BA'))]; t = {}
    for k, y in (('Side', 0), ('Heat', 600)):
        for i, q in enumerate('AB'): t[k + q] = texp(m, k + q, 'T_Pyro_puff_' + ('A' if k == 'Side' else 'B'), y + i * 280, ST.SAMPLERTYPE_MASKS); link(at[i], '', t[k + q], 'UVs')
    side, heat = lerp(m, t['SideA'], 'RGB', t['SideB'], 'RGB', mix, '', -400, 0), lerp(m, t['HeatA'], 'RGB', t['HeatB'], 'RGB', mix, '', -400, 600)
    def one(ch, y): e = node(m, u.MaterialExpressionComponentMask, -250, y, r=ch == 'r', g=ch == 'g', b=ch == 'b', a=False); link(heat, '', e, ''); return e
    front, hot, solid_ = one('r', 550), one('g', 650), one('b', 750); rag = code(m, 'Smoke', 'Smoke.usf', u.CustomMaterialOutputType.CMOT_FLOAT2, dict(Uv=node(m, u.MaterialExpressionTextureCoordinate, -700, 3100), Solid=solid_, Grain=node(m, u.MaterialExpressionTextureObjectParameter, -700, 3250, parameter_name='Grain', texture=EA.load_asset(G + 'Textures/T_Grain_M'), sampler_type=ST.SAMPLERTYPE_MASKS)), -400, 3100)
    solid_, pale = (node(m, u.MaterialExpressionComponentMask, -200, 3100 + 100 * i, r=not i, g=bool(i), b=False, a=False) for i in range(2)); [link(rag, '', q_, '') for q_ in (solid_, pale)]; hot = both(MUL, hot, '', fixed(m, u.MaterialExpressionAdd, fixed(m, MUL, pale, '', .5, -100, 3300), '', .5, 0, 3300), '', -80, 650)
    dull = fixed(m, u.MaterialExpressionSubtract, hot, '', .17, -180, 650); hot = node(m, u.MaterialExpressionSaturate, -60, 650); link(fixed(m, MUL, dull, '', 1.205, -120, 650), '', hot, '')   # gas that has nearly gone cold no longer glows, or pale smoke turns pink
    def lit(name, light, first, y): f = colour(m, name, first, y); return both(MUL, both(ADD, both(u.MaterialExpressionDotProduct, side, '', f, '', -100, y), '', both(MUL, front, '', f, 'A', -100, y + 80), '', 50, y), '', colour(m, *light, y + 200), '', 200, y)
    light = both(ADD, lit('SunFrom', ('SunLight', (3.3, 2.85, 2.35, 0)), (.3, .3, .3, .3), 1700), '', lit('SkyFrom', ('SkyLight', (.55, .62, .72, 0)), (.2, .2, .4, .2), 2150), '', 350, 1800)
    body = both(MUL, both(MUL, both(MUL, light, '', pale, '', 420, 1800), '', colour(m, 'Smoke', (.1, .09, .08, 0), 2600), '', 500, 1800), '', solid_, '', 650, 1500)
    h2 = both(MUL, hot, '', hot, '', -50, 700); h3 = both(MUL, h2, '', hot, '', 50, 800); h5 = both(MUL, h3, '', h2, '', 150, 900); tint = lambda h, v, y: both(MUL, h, '', node(m, u.MaterialExpressionConstant3Vector, 100, y + 80, constant=u.LinearColor(*v, 0)), '', 300, y)
    flame = both(MUL, both(ADD, both(ADD, tint(h3, (14., 3.6, .25), 700), '', tint(h3, (0, .6, 0), 850), '', 450, 750), '', tint(h5, (0, 7.5, 2.6), 1000), '', 550, 800), '', scalar(m, 'Fire', 1., 1250), '', 650, 800)   # from dull red through orange to nearly white
    cool = node(m, u.MaterialExpressionOneMinus, 700, 1650); hide = node(m, u.MaterialExpressionSaturate, 600, 1650); link(both(MUL, hot, '', node(m, u.MaterialExpressionConstant, 400, 1700, r=7.), '', 500, 1650), '', hide, ''); link(hide, '', cool, ''); body = both(MUL, body, '', cool, '', 750, 1500)   # burning gas glows and is not lit by the sun: pale smoke under red fire looked pink
    soft = node(m, u.MaterialExpressionDepthFade, 400, 1300, fade_distance_default=30.); link(scalar(m, 'Soft', 30., 2900), '', soft, 'FadeDistance'); near = both(MUL, soft, '', scalar(m, 'Fade', 1., 2750), '', 600, 1300)   # softens where smoke meets the ground or a vehicle
    ME.connect_material_property(both(MUL, both(ADD, body, '', flame, '', 800, 1000), '', near, '', 950, 1000), '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(both(MUL, solid_, '', near, '', 950, 1300), '', P.MP_OPACITY); return done(m)
pyro()
TILES = {'GroundNear': (24.286, 15.), 'GroundFar': (100., 79.286)}   # repeats of the 2.8 m surfaces across each ground model
for n, (a, b) in TILES.items():
    own = n
    p = G + 'Materials/MI_' + n
    if EA.does_asset_exist(p): EA.delete_asset(p)
    i = TOOLS.create_asset('MI_' + n, G + 'Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i, gm); ME.set_material_instance_texture_parameter_value(i, 'Mask', EA.load_asset(G + f'Textures/T_{own}_M')); ME.set_material_instance_texture_parameter_value(i, 'Tint', EA.load_asset(G + f'Textures/T_{own}_Tint')); ME.set_material_instance_vector_parameter_value(i, 'Tiles', u.LinearColor(a, b, 0, 0)); ME.update_material_instance(i); EA.load_asset(G + 'Meshes/SM_' + n).set_material(0, i)
painted = [stem(f)[3:] for f in fb]; painted += [q for q in (stem(f)[2:-3] for f in tex if f.endswith('_BC.jpg')) if q not in painted and q not in ('Soil', 'Turf', 'Stones', 'Burnt', 'Meadow', 'Leaves', 'Plough', 'Rock', 'Gravel')]   # some textures are shared by several models, such as Stone by Stone_0 to Stone_9
for n in painted:
    mesh = EA.load_asset(G + 'Meshes/SM_' + n) if EA.does_asset_exist(G + 'Meshes/SM_' + n) else None
    if n in TILES or n in ('OakLeaf', 'AshLeaf', 'Wood') or not EA.does_asset_exist(G + f'Textures/T_{n}_BC'): continue   # moving parts such as Tank_Turret are painted below
    has_n = EA.does_asset_exist(G + f'Textures/T_{n}_N'); parent = flat if not has_n else thin if n.startswith(('HQ_', 'Tuft', 'Crate', 'Truck', 'Soldier', 'Troop', 'Chute')) or EA.does_asset_exist(G + f'Meshes/SM_{n}_Prop') or EA.does_asset_exist(G + f'Meshes/SM_{n}_Rotor') or EA.does_asset_exist(G + f'Meshes/SM_{n}_Doors') else solid; p = G + 'Materials/MI_' + n
    if EA.does_asset_exist(p): EA.delete_asset(p)
    i = TOOLS.create_asset('MI_' + n, G + 'Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i, parent)
    for par, suf in (('BC', 'BC'), ('Masks', 'M')) + ((('Normal', 'N'),) if has_n else ()): ME.set_material_instance_texture_parameter_value(i, par, EA.load_asset(G + f'Textures/T_{n}_{suf}'))
    if has_n and (n.startswith(('Stone', 'Ruin', 'Soldier', 'Tuft', 'Troop', 'Chute')) or re.match('V[A-Z]', n)): ME.set_material_instance_scalar_parameter_value(i, 'Shine', .15)
    if has_n and n.startswith(('F16', 'F35', 'Typhoon', 'Su35', 'Su57', 'J10', 'J20', 'B1B', 'H6K', 'Reaper', 'WingLoong', 'Lancet')): ME.set_material_instance_scalar_parameter_value(i, 'Shine', .22)   # matt paint: low sun must not turn dark grey wings white
    if has_n: ME.set_material_instance_scalar_parameter_value(i, 'Gain', next((g for q, g in GAIN if n.startswith(q)), 1.))
    if n == 'Debris': ME.set_material_instance_scalar_parameter_value(i, 'Char', .7)   # sooty, or torn metal shines like new in the flash
    tile = os.path.join(SRC, 'Detail', n + '.txt')
    if has_n and os.path.exists(tile): rep, much = [float(v) for v in open(tile).read().split()]; ME.set_material_instance_scalar_parameter_value(i, 'DetailTile', rep); ME.set_material_instance_scalar_parameter_value(i, 'Detail', much)
    ME.update_material_instance(i); mesh and mesh.set_material(0, i)
for f in fb:   # turrets, guns, wheels and track links use the paint of the vehicle they belong to
    n = stem(f)[3:]; own = 'V' + n.split('_')[1] if re.match(r'V\d', n) else n.rsplit('_', 1)[0]   # houses are built from shared surfaces: V0a_Brick wears VBrick
    if n.startswith(('Wood_', 'Land_')): continue
    if '_' in n and not EA.does_asset_exist(G + f'Textures/T_{n}_BC'):
        if n.endswith('_Glass'): EA.load_asset(G + 'Meshes/SM_' + n).set_material(0, EA.load_asset(G + 'Materials/M_Canopy')); continue
        if EA.does_asset_exist(G + 'Materials/MI_' + own): EA.load_asset(G + 'Meshes/SM_' + n).set_material(0, EA.load_asset(G + 'Materials/MI_' + own))
        else: fails.append(f'no paint for {n}')
for f in men:   # each soldier and its two lighter versions wear the same uniform
    n = stem(f); o = EA.load_asset(G + 'Meshes/' + n); own = 'MI_Troop_' + n.split('_')[2]
    if not o or not EA.does_asset_exist(G + 'Materials/' + own): fails.append(f'no uniform for {n}'); continue
    L = list(o.get_editor_property('materials')); [q.set_editor_property('material_interface', EA.load_asset(G + 'Materials/' + own)) for q in L]; o.set_editor_property('materials', L)
# Lighter copies of every detailed model for when it is small in the picture; up close the full model is always shown.
try:
    LIB = u.get_editor_subsystem(u.StaticMeshEditorSubsystem) if hasattr(u, 'StaticMeshEditorSubsystem') else u.EditorStaticMeshLibrary; one_, all_ = ((u.StaticMeshReductionSettings, u.StaticMeshReductionOptions) if hasattr(u, 'StaticMeshReductionSettings') else (u.EditorScriptingMeshReductionSettings, u.EditorScriptingMeshReductionOptions)); lighter = 0
    for f in fb:
        n = stem(f)[3:]; mesh = EA.load_asset(G + 'Meshes/SM_' + n)
        if not mesh or n.startswith(('Ground', 'Country', 'Sky', 'Card', 'Wire', 'Ruin', 'Grass', 'Land', 'River', 'Wood', 'Chute')) or n.endswith(('Leaf', 'Glass', 'Mid')): continue
        tris = mesh.get_num_triangles(0)
        if tris < 700: continue
        # share of the triangles kept, and how much of the picture's height the model fills when that version takes over
        steps = ((1., 1.), (.45, .10), (.18, .045)) if n.startswith(('Tuft', 'Sandbag', 'Bark')) else ((1., 1.), (.50, .30), (.20, .12), (.07, .045)) if tris > 8000 else ((1., 1.), (.45, .10), (.15, .04))
        o = all_(); o.set_editor_property('auto_compute_lod_screen_size', False); L = []
        for keep, size in steps: q = one_(); q.set_editor_property('percent_triangles', keep); q.set_editor_property('screen_size', size); L.append(q)
        o.set_editor_property('reduction_settings', L); lighter += LIB.set_lods(mesh, o) > 1
    note(f'{lighter} models have lighter versions for the distance')
except Exception as e: u.log_warning(f'FLIMPORT no lighter versions: {e}')   # the game still works without them, only slower
EA.save_directory(G, only_if_is_dirty=False, recursive=True)
for x in fails: u.log_error('FLIMPORT FAILED ' + x)
note('DONE' if not fails else f'FINISHED WITH {len(fails)} PROBLEMS')
