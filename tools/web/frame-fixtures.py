"""Prepare small source-only matching frame-cost fixtures against this checkout's engine.

python tools/web/frame-fixtures.py examples
No engine copy, process, window or sound device is made here.
"""
from pathlib import Path
import json,os,re,shutil,sys

ROOT=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
template=(ROOT/'tools/web/frame-native.blood.in').read_text(encoding='utf-8')
first=(ROOT/'tools/sack/first_game.blood').read_text(encoding='utf-8')
starter=''.join(re.search(r'const '+name+r': str = r#"(.*?)"#',first,re.S)[1] for name in ['DEEP','PAGES'])
models='''for path in ["mirror.gltf", "red.gltf", "blue.gltf"] {
        let store = assets.Assets.new(); let handle = store.load<assets.Model>(path)
        while store.waiting()>0 {
            for want in store.take_wants() { store.supply(want, std.sys.Fs.read("ASSETS/${want.path}")?) }
            let _ = store.work(1_000_000_000)
        }
        let model = platform.model_from(store,handle) catch { e => fail gpu.Error { what:e.what.clone(), why:e.why.clone() } }
        r.add_model(mut g,path,model)?
    }'''
images='''for name in ["grass", "earth", "rock", "moss"] { for kind in ["", "-normal", "-height"] {
        let path="$name$kind.png"
        let image=image.png_decode(std.sys.Fs.read("ASSETS/$path")?,image.Caps.default(),.Libpng) catch { _ => fail gpu.Error { what:"decode terrain image",why:path.clone() } }
        r.add_image(mut g,path,image.w,image.h,image.pixels)?
    } }'''
cases=[]
def add(key,source,original,world,loan,needs='',stack='platform.Native',assets=None,load='',play=False,more=''):
    name='frame_'+key;folder=out/('frame_cost_'+key);folder.mkdir(exist_ok=True)
    source=source.replace(original,name)
    if assets:
        dest=folder/'assets';dest.mkdir(exist_ok=True)
        for path in (ROOT/assets).rglob('*'):
            if path.is_file():
                target=dest/path.relative_to(ROOT/assets);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
        asset_path=dest.relative_to(ROOT).as_posix()
        source=re.sub(r'assets: "[^"]+"','assets: "'+asset_path+'"',source)
        load=load.replace('ASSETS',asset_path)
    (folder/'game.blood').write_bytes(source.encode('utf-8'))
    native=template
    for a,b in {'NAME':name,'WORLD':world.replace(original,name),'LOAN':loan.replace(original,name),'NEEDS':needs,'STACK':stack,'LOAD':load,'EVENTS':'if frame==3 { events=[.From(.Keys(1)),.Down(.Enter),.Up(.Enter)] }' if play else ''}.items():native=native.replace(a,b)
    (folder/'native.blood').write_bytes(native.encode('utf-8'))
    deps=['sack','gpu','render','lens','assets','pages','screen','phys3','liquid','ground','worlds','light','rays']
    package='Package {\n name: "'+name+'"\n entry: "'+name+'.main"\n caps: [.Fs,.Stdio,.Env,.Scheduler]\n deps: [\n'+''.join(' Dep { name: "'+dep+'" }\n' for dep in deps)+' Dep { name: "platform",allow_ffi:true,caps:[.Fs,.Stdio,.Scheduler] }\n Dep { name:"math",source:.Blood }\n Dep { name:"image",source:.Blood }\n ]\n}\n'
    (folder/'package.blood').write_bytes(package.encode('utf-8'))
    cases.append({'name':key,'package':name,'folder':folder.as_posix(),'native':name+'.native.main','play':play,'rays':key=='mirror_rays','baseline':False})

source=starter.replace('NAME','frame_starter').replace('TITLE','Frame starter')
add('starter',source,'frame_starter','frame_starter.World','screen.show(t.world.front.ui)',needs='screen.Easel, ',stack='platform.Native, screen.Screen',play=True)
mirror=(ROOT/'examples/web_ray_check/game.blood').read_text(encoding='utf-8')
for key,reflections,quality in [('mirror_low','Screen','Low'),('mirror_screen','Screen','High'),('mirror_rays','ScreenAndRays','High')]:
    source=mirror.replace('reflections: .ScreenAndRays,','reflections: .'+reflections+', reflection_quality: .'+quality+',')
    add(key,source,'web_ray_check','web_ray_check.World','web_ray_check.settings(t.world)',needs='lens.Camera, ',assets='examples/web_ray_check/assets',load=models)
sea=(ROOT/'examples/web_sea/game.blood').read_text(encoding='utf-8')
add('sea',sea,'web_sea','web_sea.Water','web_sea.show(t.world)',needs='liquid.Shelf, ',stack='platform.Native, liquid.Show')
ground=(ROOT/'examples/web_ground_check/game.blood').read_text(encoding='utf-8')
add('ground',ground,'web_ground_check','web_ground_check.Island','web_ground_check.show(t.world)',needs='ground.Shelf, ',stack='platform.Native, ground.Show',assets='examples/web_ground_check/assets',load=images)
pool=(ROOT/'examples/liquid_check/pond.blood').read_text(encoding='utf-8')
pool=pool.replace('s.model(sack.Model { path: "liquid/glass" }, sack.Transform3.at(math.Vec3.new(-1.3, 1.1, -2.7)))','')
pool+='''\n/// The existing pool fixture without its separately registered demonstration glass pane.
pub fn main() -> u8 needs { platform.Computer } {
 provide { platform.Native,liquid.Show } { platform.play_with<Pond>("Pool",platform.DesktopOptions {}) { w => liquid.show(w.liquid,w.transform) } }
}\n'''
add('pool',pool,'liquid_check','liquid_check.Pond','liquid.show(t.world.liquid,t.world.transform)',needs='liquid.Shelf, ',stack='platform.Native, liquid.Show')
lamps=starter.replace('NAME','frame_lamps').replace('TITLE','Four lamps')
lamps=lamps.replace('platform.Native, screen.Screen','platform.Native, light.Dynamic(light.Options {}), screen.Screen')
seam='let side = YARD * 2.0 + 1.0'
assert lamps.count(seam)==1
lamps=lamps.replace(seam,'''for x in [-3.0f32,3.0] { for z in [-3.0f32,3.0] { scene.light(sack.Light { intensity:1000000.0,range:12.0,color:sack.Color.rgb(1.0,0.65,0.35) },sack.Transform3.at(math.Vec3.new(x,3.0,z))) } }
    '''+seam)
add('lamps',lamps,'frame_lamps','frame_lamps.World','screen.show(t.world.front.ui)',needs='screen.Easel, ',stack='platform.Native, light.Dynamic(light.Options {}), screen.Screen',play=True)
manifest=ROOT/'.scratch/frame-cost/cases.json';manifest.parent.mkdir(parents=True,exist_ok=True)
manifest.write_text(json.dumps(cases,indent=2)+'\n',encoding='utf-8')
print('PASS prepared '+str(len(cases))+' source-only cases')
