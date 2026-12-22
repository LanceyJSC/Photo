"""Imports the exported models, textures and sounds and builds the materials. Runs inside Unreal:
UnrealEditor-Cmd FrontlineCommand.uproject -ExecutePythonScript=Import/import_assets.py -nullrhi"""
import glob, os, sys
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
    if n == 'T_Blast': t.set_editor_property('mip_gen_settings', u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    if f.endswith('.png'): t.set_editor_property('address_x', u.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
def fbx(t):
    o = u.FbxImportUI(); o.set_editor_property('import_mesh', True); o.set_editor_property('import_as_skeletal', False); o.set_editor_property('import_materials', False); o.set_editor_property('import_textures', False); o.set_editor_property('automated_import_should_detect_type', False); o.set_editor_property('mesh_type_to_import', u.FBXImportType.FBXIT_STATIC_MESH)
    d = o.static_mesh_import_data; d.set_editor_property('combine_meshes', True); d.set_editor_property('auto_generate_collision', False); d.set_editor_property('generate_lightmap_u_vs', False); d.set_editor_property('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); t.options = o; t.factory = u.FbxFactory()
fb = sorted(glob.glob(SRC + '/Meshes/*.fbx')); run(fb, G + 'Meshes', fbx); note(f'{len(fb)} models')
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
    if inst: ME.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    ME.recompile_material(m); EA.save_loaded_asset(m); return m
def lerp(m, a, ao, b, bo, f, fo, x, y): e = node(m, u.MaterialExpressionLinearInterpolate, x, y); ME.connect_material_expressions(a, ao, e, 'A'); ME.connect_material_expressions(b, bo, e, 'B'); ME.connect_material_expressions(f, fo, e, 'Alpha'); return e
def fixed(m, cls, a, ao, v, x, y): e = node(m, cls, x, y, const_b=v); ME.connect_material_expressions(a, ao, e, 'A'); return e   # a, with a plain number as the other side
def baked(name, two):
    m = material(name, two=two); bc = texp(m, 'BC', 'T_Plate_BC', -400); mk = texp(m, 'Masks', 'T_Plate_M', 0, ST.SAMPLERTYPE_MASKS); n = texp(m, 'Normal', 'T_Plate_N', 400, ST.SAMPLERTYPE_NORMAL)
    soot = node(m, u.MaterialExpressionLinearInterpolate, -350, -400); ME.connect_material_expressions(bc, 'RGB', soot, 'A'); ME.connect_material_expressions(mul(m, bc, 'RGB', scalar(m, 'Soot', .15, 950), '', -500, -600), '', soot, 'B'); ME.connect_material_expressions(scalar(m, 'Char', 0., 1100), '', soot, 'Alpha')   # Char 1 = burnt out
    # life-size scratches and wear over the baked paint, so close-ups stay sharp. DetailTile is how often they repeat across the model's picture, Detail how strong they are
    uv = node(m, u.MaterialExpressionTextureCoordinate, -1200, 1300); at = mul(m, uv, '', scalar(m, 'DetailTile', 8., 1300), '', -1000, 1300); dm = texp(m, 'DetailMask', 'T_Detail_M', 1450, ST.SAMPLERTYPE_MASKS); dn = texp(m, 'DetailNormal', 'T_Detail_N', 1750, ST.SAMPLERTYPE_NORMAL); [ME.connect_material_expressions(at, '', q, 'UVs') for q in (dm, dn)]; amt = scalar(m, 'Detail', 0., 2050)
    add = lambda a, ao, b, bo, x, y: (lambda e: (ME.connect_material_expressions(a, ao, e, 'A'), ME.connect_material_expressions(b, bo, e, 'B'), e)[2])(node(m, u.MaterialExpressionAdd, x, y)); times = lambda a, ao, v, x, y: fixed(m, u.MaterialExpressionMultiply, a, ao, v, x, y); plus = lambda a, ao, v, x, y: fixed(m, u.MaterialExpressionAdd, a, ao, v, x, y)
    f = plus(mul(m, plus(add(times(dm, 'R', .9, -450, 1400), '', times(dm, 'G', .45, -450, 1500), '', -300, 1450), '', -.675, -200, 1450), '', amt, '', -100, 1450), '', 1., 0, 1450); rough = add(mk, 'G', mul(m, plus(times(dm, 'G', -.22, -300, 1600), '', .11, -200, 1600), '', amt, '', -100, 1600), '', 0, 1600)
    bend = mul(m, mul(m, dn, 'RGB', node(m, u.MaterialExpressionConstant3Vector, -450, 1900, constant=u.LinearColor(.6, .6, 0, 0)), '', -300, 1800), '', amt, '', -150, 1800)
    ME.connect_material_property(mul(m, soot, '', f, '', 100, -400), '', P.MP_BASE_COLOR); ME.connect_material_property(rough, '', P.MP_ROUGHNESS); ME.connect_material_property(mk, 'B', P.MP_METALLIC); ME.connect_material_property(add(n, 'RGB', bend, '', 50, 400), '', P.MP_NORMAL)
    ME.connect_material_property(scalar(m, 'Shine', .5, 2200), '', P.MP_SPECULAR); ME.connect_material_property(mul(m, mul(m, bc, 'RGB', mk, 'R', -350, -200), '', scalar(m, 'Glow', 12., 700), '', -150, -200), '', P.MP_EMISSIVE_COLOR); return done(m, True)
def baked_flat(name):   # no normal map, for grass and wire
    m = material(name, two=True); bc = texp(m, 'BC', 'T_Plate_BC', -400); mk = texp(m, 'Masks', 'T_Plate_M', 0, ST.SAMPLERTYPE_MASKS); ME.connect_material_property(bc, 'RGB', P.MP_BASE_COLOR); ME.connect_material_property(mk, 'G', P.MP_ROUGHNESS); ME.connect_material_property(mk, 'B', P.MP_METALLIC); ME.connect_material_property(scalar(m, 'Shine', .15, 700), '', P.MP_SPECULAR); return done(m, True)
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
    ME.connect_material_property(lerp(m, col, '', mul(m, col, '', wet, '', 700, -400), '', mask, 'G', 880, -600), '', P.MP_BASE_COLOR); ME.connect_material_property(lerp(m, three('M', 200, 'G'), '', scalar(m, 'WetRough', .07, 1900), '', mask, 'G', 880, 200), '', P.MP_ROUGHNESS)
    flat_n = node(m, u.MaterialExpressionConstant3Vector, 560, 900, constant=u.LinearColor(0, 0, 1, 0)); ME.connect_material_property(lerp(m, three('N', 700), '', flat_n, '', mask, 'G', 880, 700), '', P.MP_NORMAL)
    ME.connect_material_property(lerp(m, scalar(m, 'Shine', .10, 2100), '', node(m, u.MaterialExpressionConstant, 700, 1100, r=.5), '', mask, 'G', 880, 1100), '', P.MP_SPECULAR); return done(m)   # dry earth hardly shines; with the usual shine it looked like snow against the sun
gm = ground()
def blast():
    """The filmed explosion: 64 frames in a square sheet. Cells holds the corners of two frames and Mix blends them."""
    m = material('M_Blast', u.BlendMode.BLEND_TRANSLUCENT, True, True); uv = node(m, u.MaterialExpressionTextureCoordinate, -1300, 0, u_tiling=.125, v_tiling=.125); c = colour(m, 'Cells', (0, 0, .125, 0), 700); t = []
    for i, chan in enumerate((('R', 'G'), ('B', 'A'))):
        ap = node(m, u.MaterialExpressionAppendVector, -1100, 200 + i * 300); ME.connect_material_expressions(c, chan[0], ap, 'A'); ME.connect_material_expressions(c, chan[1], ap, 'B'); ad = node(m, u.MaterialExpressionAdd, -950, i * 300); ME.connect_material_expressions(uv, '', ad, 'A'); ME.connect_material_expressions(ap, '', ad, 'B'); s = texp(m, f'Film{i}', 'T_Blast', i * 300); ME.connect_material_expressions(ad, '', s, 'UVs'); t.append(s)
    mix = scalar(m, 'Mix', 0., 900); col = lerp(m, t[0], 'RGB', t[1], 'RGB', mix, '', -400, 0); al = lerp(m, t[0], 'A', t[1], 'A', mix, '', -400, 300); pw = node(m, u.MaterialExpressionPower, -250, 0, const_exponent=1.3); ME.connect_material_expressions(col, '', pw, 'Base')
    hot = node(m, u.MaterialExpressionSaturate, -120, 1050); red = node(m, u.MaterialExpressionComponentMask, -200, 950, r=True, g=False, b=False, a=False); ME.connect_material_expressions(pw, '', red, '')
    ME.connect_material_expressions(fixed(m, u.MaterialExpressionSubtract, fixed(m, u.MaterialExpressionMultiply, red, '', 1.6, -180, 1000), '', .3, -150, 1000), '', hot, '')   # the brightest parts of the film are cream: only they are turned to orange fire, the smoke keeps its grey
    ME.connect_material_property(mul(m, pw, '', lerp(m, colour(m, 'Smoke', (2.15, 1.7, 1.3, 0), 1050), '', colour(m, 'Heat', (2.4, 1.2, .45, 0), 1250), '', hot, '', -110, 1100), '', -100, 0), '', P.MP_EMISSIVE_COLOR); fade = node(m, u.MaterialExpressionDepthFade, -250, 500, fade_distance_default=24.); ME.connect_material_property(mul(m, mul(m, al, '', scalar(m, 'Fade', 1., 1200), '', -250, 300), '', fade, '', -100, 300), '', P.MP_OPACITY); return done(m)
blast()
TILES = {'GroundNear': (24.286, 15.), 'GroundFar': (100., 79.286), 'GroundEdge': (100., 79.286)}   # repeats of the 2.8 m surfaces across each ground model
for n, (a, b) in TILES.items():
    own = 'GroundFar' if n == 'GroundEdge' else n
    p = G + 'Materials/MI_' + n
    if EA.does_asset_exist(p): EA.delete_asset(p)
    i = TOOLS.create_asset('MI_' + n, G + 'Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i, gm); ME.set_material_instance_texture_parameter_value(i, 'Mask', EA.load_asset(G + f'Textures/T_{own}_M')); ME.set_material_instance_texture_parameter_value(i, 'Tint', EA.load_asset(G + f'Textures/T_{own}_Tint')); ME.set_material_instance_vector_parameter_value(i, 'Tiles', u.LinearColor(a, b, 0, 0)); ME.update_material_instance(i); EA.load_asset(G + 'Meshes/SM_' + n).set_material(0, i)
painted = [stem(f)[3:] for f in fb]; painted += [q for q in (stem(f)[2:-3] for f in tex if f.endswith('_BC.jpg')) if q not in painted and q not in ('Soil', 'Turf', 'Stones')]   # some textures are shared by several models, such as Stone by Stone_0 to Stone_9
for n in painted:
    mesh = EA.load_asset(G + 'Meshes/SM_' + n) if EA.does_asset_exist(G + 'Meshes/SM_' + n) else None
    if n in TILES or not EA.does_asset_exist(G + f'Textures/T_{n}_BC'): continue   # moving parts such as Tank_Turret are painted below
    has_n = EA.does_asset_exist(G + f'Textures/T_{n}_N'); parent = flat if not has_n else thin if n.startswith(('HQ_', 'Tuft', 'Crate', 'Soldier')) or EA.does_asset_exist(G + f'Meshes/SM_{n}_Prop') or EA.does_asset_exist(G + f'Meshes/SM_{n}_Rotor') or EA.does_asset_exist(G + f'Meshes/SM_{n}_Doors') else solid; p = G + 'Materials/MI_' + n
    if EA.does_asset_exist(p): EA.delete_asset(p)
    i = TOOLS.create_asset('MI_' + n, G + 'Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i, parent)
    for par, suf in (('BC', 'BC'), ('Masks', 'M')) + ((('Normal', 'N'),) if has_n else ()): ME.set_material_instance_texture_parameter_value(i, par, EA.load_asset(G + f'Textures/T_{n}_{suf}'))
    if has_n and n.startswith(('Stone', 'Ruin', 'Soldier', 'Tuft')): ME.set_material_instance_scalar_parameter_value(i, 'Shine', .15)
    if n == 'Debris': ME.set_material_instance_scalar_parameter_value(i, 'Char', .7)   # sooty, or torn metal shines like new in the flash
    tile = os.path.join(SRC, 'Detail', n + '.txt')
    if has_n and os.path.exists(tile): rep, much = [float(v) for v in open(tile).read().split()]; ME.set_material_instance_scalar_parameter_value(i, 'DetailTile', rep); ME.set_material_instance_scalar_parameter_value(i, 'Detail', much)
    ME.update_material_instance(i); mesh and mesh.set_material(0, i)
for f in fb:   # turrets, guns, wheels and track links use the paint of the vehicle they belong to
    n = stem(f)[3:]; own = n.rsplit('_', 1)[0]
    if '_' in n and not EA.does_asset_exist(G + f'Textures/T_{n}_BC'):
        if EA.does_asset_exist(G + 'Materials/MI_' + own): EA.load_asset(G + 'Meshes/SM_' + n).set_material(0, EA.load_asset(G + 'Materials/MI_' + own))
        else: fails.append(f'no paint for {n}')
EA.save_directory(G, only_if_is_dirty=False, recursive=True)
for x in fails: u.log_error('FLIMPORT FAILED ' + x)
note('DONE' if not fails else f'FINISHED WITH {len(fails)} PROBLEMS')
