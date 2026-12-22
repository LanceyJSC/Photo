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
def baked(name, two):
    m = material(name, two=two); bc = texp(m, 'BC', 'T_Plate_BC', -400); mk = texp(m, 'Masks', 'T_Plate_M', 0, ST.SAMPLERTYPE_MASKS); n = texp(m, 'Normal', 'T_Plate_N', 400, ST.SAMPLERTYPE_NORMAL)
    soot = node(m, u.MaterialExpressionLinearInterpolate, -350, -400); ME.connect_material_expressions(bc, 'RGB', soot, 'A'); ME.connect_material_expressions(mul(m, bc, 'RGB', scalar(m, 'Soot', .055, 950), '', -500, -600), '', soot, 'B'); ME.connect_material_expressions(scalar(m, 'Char', 0., 1100), '', soot, 'Alpha')   # Char 1 = burnt out
    ME.connect_material_property(soot, '', P.MP_BASE_COLOR); ME.connect_material_property(mk, 'G', P.MP_ROUGHNESS); ME.connect_material_property(mk, 'B', P.MP_METALLIC); ME.connect_material_property(n, 'RGB', P.MP_NORMAL)
    ME.connect_material_property(mul(m, mul(m, bc, 'RGB', mk, 'R', -350, -200), '', scalar(m, 'Glow', 12., 700), '', -150, -200), '', P.MP_EMISSIVE_COLOR); return done(m, True)
def baked_flat(name):   # no normal map, for grass and wire
    m = material(name, two=True); bc = texp(m, 'BC', 'T_Plate_BC', -400); mk = texp(m, 'Masks', 'T_Plate_M', 0, ST.SAMPLERTYPE_MASKS); ME.connect_material_property(bc, 'RGB', P.MP_BASE_COLOR); ME.connect_material_property(mk, 'G', P.MP_ROUGHNESS); ME.connect_material_property(mk, 'B', P.MP_METALLIC); return done(m, True)
solid, thin, flat = baked('M_Baked', False), baked('M_BakedTwoSided', True), baked_flat('M_BakedFlat')
m = material('M_Face'); t = texp(m, 'Face', 'T_CardBack', -200); d = colour(m, 'Tint', (1, 1, 1, 1), 200); b = mul(m, t, 'RGB', d, '', -350, 0); ME.connect_material_property(b, '', P.MP_BASE_COLOR); ME.connect_material_property(mul(m, b, '', scalar(m, 'Lift', .16, 500), '', -150, 200), '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(scalar(m, 'Rough', .9, 650), '', P.MP_ROUGHNESS); ME.connect_material_property(scalar(m, 'Shine', 0., 800), '', P.MP_SPECULAR); done(m)   # no shine, or the low sun washes the photos out
m = material('M_Horizon'); ME.connect_material_property(colour(m, 'Color', (.075, .068, .030, 1), 0), '', P.MP_BASE_COLOR); ME.connect_material_property(scalar(m, 'Rough', 1., 300), '', P.MP_ROUGHNESS); ME.connect_material_property(scalar(m, 'Shine', 0., 450), '', P.MP_SPECULAR); done(m)
m = material('M_Number', u.BlendMode.BLEND_MASKED); uv = node(m, u.MaterialExpressionTextureCoordinate, -1200, 0, u_tiling=.125, v_tiling=.25); off = node(m, u.MaterialExpressionVectorParameter, -1200, 200, parameter_name='UVOff', default_value=u.LinearColor(0, 0, 0, 0)); mask = node(m, u.MaterialExpressionComponentMask, -1050, 200, r=True, g=True, b=False, a=False); ME.connect_material_expressions(off, '', mask, '')
add = node(m, u.MaterialExpressionAdd, -900, 0); ME.connect_material_expressions(uv, '', add, 'A'); ME.connect_material_expressions(mask, '', add, 'B'); t = texp(m, 'Numbers', 'T_Numbers', 0); ME.connect_material_expressions(add, '', t, 'UVs'); c = colour(m, 'Color', (.88, .80, .62, 1), 300)
ME.connect_material_property(c, '', P.MP_BASE_COLOR); ME.connect_material_property(mul(m, c, '', scalar(m, 'Lift', .45, 500), '', -300, 300), '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(t, 'A', P.MP_OPACITY_MASK); done(m)
m = material('M_Sprite', u.BlendMode.BLEND_TRANSLUCENT, True, True); t = texp(m, 'Sprite', 'T_Glow', 0); c = colour(m, 'Color', (1, 1, 1, 1), 300); ME.connect_material_property(mul(m, t, 'RGB', c, '', -350, 0), '', P.MP_EMISSIVE_COLOR); fade = node(m, u.MaterialExpressionDepthFade, -350, 500, fade_distance_default=18.); ME.connect_material_property(mul(m, mul(m, t, 'A', c, 'A', -350, 300), '', fade, '', -150, 300), '', P.MP_OPACITY); done(m)
m = material('M_Flat', u.BlendMode.BLEND_TRANSLUCENT, True, True); c = colour(m, 'Color', (1, 1, 1, .5), 0); ME.connect_material_property(c, '', P.MP_EMISSIVE_COLOR); ME.connect_material_property(c, 'A', P.MP_OPACITY); done(m)
for f in fb:
    n = stem(f)[3:]; mesh = EA.load_asset(G + 'Meshes/SM_' + n)
    if not mesh or not EA.does_asset_exist(G + f'Textures/T_{n}_BC'): continue   # moving parts such as Tank_Turret are painted below
    has_n = EA.does_asset_exist(G + f'Textures/T_{n}_N'); parent = flat if not has_n else thin if n.startswith('HQ_') else solid; p = G + 'Materials/MI_' + n
    if EA.does_asset_exist(p): EA.delete_asset(p)
    i = TOOLS.create_asset('MI_' + n, G + 'Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); ME.set_material_instance_parent(i, parent)
    for par, suf in (('BC', 'BC'), ('Masks', 'M')) + ((('Normal', 'N'),) if has_n else ()): ME.set_material_instance_texture_parameter_value(i, par, EA.load_asset(G + f'Textures/T_{n}_{suf}'))
    ME.update_material_instance(i); mesh.set_material(0, i)
for f in fb:   # turrets, guns, wheels and track links use the paint of the vehicle they belong to
    n = stem(f)[3:]; own = n.rsplit('_', 1)[0]
    if '_' in n and not EA.does_asset_exist(G + 'Materials/MI_' + n):
        if EA.does_asset_exist(G + 'Materials/MI_' + own): EA.load_asset(G + 'Meshes/SM_' + n).set_material(0, EA.load_asset(G + 'Materials/MI_' + own))
        else: fails.append(f'no paint for {n}')
EA.save_directory(G, only_if_is_dirty=False, recursive=True)
for x in fails: u.log_error('FLIMPORT FAILED ' + x)
note('DONE' if not fails else f'FINISHED WITH {len(fails)} PROBLEMS')
