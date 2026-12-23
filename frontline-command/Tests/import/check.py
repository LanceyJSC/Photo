"""Runs the import script against a stand-in for Unreal's Python, to see that every model gets its paint and every name exists. It cannot tell whether Unreal accepts the calls."""
import sys, types, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../Unreal')); made, worn, links, calls = {}, {}, {}, []
class Any:
    def __init__(s, *a, **k): s.__dict__['p'] = {}; s.a = a
    def __getattr__(s, n):
        if n.startswith('__'): raise AttributeError(n)
        v = Any(); s.__dict__[n] = v; return v
    def __call__(s, *a, **k): return Any()
    def set_editor_property(s, k, v): s.p[k] = v
    def get_editor_property(s, k): return s.p.get(k, [Any()] if k == 'materials' else Any())
class Asset(Any):
    def set_material(s, i, m): assert m is not None, s.path; worn[s.path.split('/')[-1]] = m.path.split('/')[-1]
    def get_num_triangles(s, i): return 9000
    def get_bounding_box(s): b = Any(); b.min = types.SimpleNamespace(x=0, y=-200, z=0); b.max = types.SimpleNamespace(x=100, y=0, z=300); return b
def asset(p, **k): a = Asset(); a.path = p; a.__dict__.update(k); made[p] = a; return a
class EA:
    does_asset_exist = staticmethod(lambda p: p in made); load_asset = staticmethod(lambda p: made.get(p)); delete_asset = staticmethod(lambda p: made.pop(p)); save_loaded_asset = save_directory = staticmethod(lambda *a, **k: 1)
class Tools:
    def import_asset_tasks(s, T): [asset(t.destination_path + '/' + t.destination_name) for t in T]
    def create_asset(s, n, d, *a): return asset(f'{d}/{n}')
class ME:
    @staticmethod
    def create_material_expression(m, c, x, y): e = Any(); e.cls = c; e.mat = m; return e
    @staticmethod
    def connect_material_expressions(a, ao, b, bo):
        assert a is not None and b is not None
        if isinstance(getattr(b, 'cls', None), type) and b.cls.__name__ == 'MaterialExpressionCustom': names = [q.p['input_name'] for q in b.p['inputs']]; assert bo in names, (bo, names)
        links.setdefault(id(b), {}).setdefault(bo, a); return True
    @staticmethod
    def set_material_instance_texture_parameter_value(i, k, t): assert t is not None, (i.path, k); i.__dict__.setdefault('tx', {})[k] = t.path
    @staticmethod
    def connect_material_property(a, ao, p): assert a is not None
    def __getattr__(s, n): return lambda *a, **k: Any()
class U(types.ModuleType):
    def __getattr__(s, n):
        if n.startswith('__'): raise AttributeError(n)
        if n[0].isupper() and not n.startswith('EL'): c = type(n, (Any,), {}); c = Meta(c); setattr(s, n, c); return c
        raise AttributeError(n)
def Meta(c):
    class M(type(c)):
        def __getattr__(k, n):
            if n.startswith('__'): raise AttributeError(n)
            return f'{c.__name__}.{n}'
    return M(c.__name__, (Any,), {})
u = U('unreal'); u.EditorAssetLibrary = EA; u.MaterialEditingLibrary = ME(); u.log = lambda m: calls.append(m); u.log_warning = u.log_error = lambda m: (calls.append(m), print(m))
u.Paths = types.SimpleNamespace(convert_relative_path_to_full=lambda p: p, project_dir=lambda: ROOT); u.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: Tools()); u.SystemLibrary = Any(); u.LinearColor = lambda *a: a; u.get_editor_subsystem = lambda c: types.SimpleNamespace(set_lods=lambda m, o: 3)
sys.modules['unreal'] = u; exec(compile(open(ROOT + '/Import/import_assets.py').read(), 'import_assets.py', 'exec'), {'__name__': 'x', '__file__': ROOT + '/Import/import_assets.py'})
bare = sorted(p.split('/')[-1] for p in made if '/Meshes/SM_' in p and p.split('/')[-1] not in worn and not re.search('SM_(Axis|Quad|Sky)$', p)); print('without paint:', bare or 'none'); print('\n'.join(q for q in calls if 'DONE' in q or 'PROBLEM' in q))
sys.exit(bool(bare) or not any('DONE' in q for q in calls))
