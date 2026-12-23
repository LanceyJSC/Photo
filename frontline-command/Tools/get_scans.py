"""Downloads the scanned surfaces and plants used on the battlefield. All are CC0 from polyhaven.com.
python get_scans.py <cache dir>"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
CURL = ['curl', '-sfL', '-m', '60', '--retry', '2', '-A', 'GameAssetFetch/1.0']
SURFACES = ['brown_mud_03', 'forrest_ground_01', 'brown_mud_rocks_01', 'brick_wall_006', 'cracked_concrete_wall', 'bark_brown_02', 'rust_coarse_01', 'burned_ground_01', 'farm_furrows', 'rocky_terrain_02', 'aerial_rocks_02', 'rocky_trail', 'forest_leaves_03', 'clay_roof_tiles_02', 'roof_slates_02', 'asphalt_02', 'stone_wall_04', 'damaged_plaster', 'worn_plaster_wall', 'roof_tiles_14', 'old_planks_02']
MODELS = ['rock_moss_set_02', 'grass_medium_01', 'dead_tree_trunk', 'dead_tree_trunk_02', 'tree_stump_02', 'dry_branches_medium_01', 'shrub_03', 'shrub_04', 'fir_sapling_medium', 'island_tree_02', 'tree_small_02']
def fetch(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path): subprocess.run(CURL + [url, '-o', path], check=True)
def info(c, n): p = f'{c}/info/{n}.json'; fetch(f'https://api.polyhaven.com/files/{n}', p); return json.load(open(p))
def surface(c, n):
    d = info(c, n)
    for want in ('Diffuse', 'nor_gl', 'Rough'): k = next(q for q in d if q.lower() == want.lower()); fetch(d[k]['2k']['jpg']['url'], f'{c}/surfaces/{n}_{want}.jpg')
def leaves(c, n):   # the cut-out and the dry colouring, which the model file leaves out
    d = info(c, n); [fetch(d[k]['1k']['jpg' if 'jpg' in d[k]['1k'] else 'png']['url'], f'{c}/surfaces/{n}_{k}.jpg') for k in ('Alpha', 'dry_diff')]
def model(c, n):
    d = info(c, n)['gltf']['1k']['gltf']; fetch(d['url'], f'{c}/mdl/{n}/{n}.gltf'); [fetch(v['url'], f'{c}/mdl/{n}/{k}') for k, v in d['include'].items()]
if __name__ == '__main__':
    with ThreadPoolExecutor(5) as X: [q.result() for q in [X.submit(surface, sys.argv[1], n) for n in SURFACES] + [X.submit(model, sys.argv[1], n) for n in MODELS]]; leaves(sys.argv[1], 'grass_medium_01')
    print('OK')
