"""Build trace-only desktop executables. Run them with stock --hand and --measure."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description='Build an owned native hitch-trace workspace without changing authored game code.')
parser.add_argument('destination',type=Path)
parser.add_argument('--game',nargs=3,action='append',metavar=('NAME','FOLDER','ENTRY'),required=True)
parser.add_argument('--tag',default='trace')
parser.add_argument('--blood',default='blood')
args=parser.parse_args()
out=args.destination.resolve();out.mkdir(parents=True,exist_ok=True)
stage=args.tag

def run(args,cwd,log):
    with (out/log).open('w',encoding='utf8') as stream:
        subprocess.run(args,cwd=cwd,check=True,stdout=stream,stderr=subprocess.STDOUT)

def patch_function(text,name,change):
    start=re.search(r'^(?:priv |pub )?fn '+re.escape(name)+r'\(',text,re.M).start()
    brace=text.index('{',start)
    # A needs clause has braces too. The body follows the fails/needs declarations.
    line=text.index('\n',start)
    brace=text.rfind('{',start,line)
    end,depth=brace+1,1
    while depth:
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[:start]+change(text[start:end])+text[end:]

def once(text,old,new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new)


work=out/'native-workspace'
def ignore(path,names):return [n for n in names if n in ['vendor','build','.git'] or n.endswith(('_tests.blood','_bench.blood'))]
shutil.copytree(root/'engine',work/'engine',dirs_exist_ok=True,ignore=ignore)
for path in (work/'engine').glob('*/package.blood'):
    original=root/'engine'/path.relative_to(work/'engine')
    text=path.read_text(encoding='utf8')
    for clause in re.finditer(r'lib_dirs: \[([^\]]+)\]',text):
        for name in re.findall(r'"([^"]+)"',clause[1]):
            if (original.parent/name).exists():shutil.copytree(original.parent/name,path.parent/name,dirs_exist_ok=True)
for name,folder,entry in args.game:
    folder=Path(folder).resolve()
    shutil.copytree(folder,work/'games'/name,dirs_exist_ok=True,ignore=ignore)
version=re.search(r'toolchain:\s*"([^"]+)"',(root/'workspace.blood').read_text(encoding='utf8'))[1]
(work/'workspace.blood').write_text('Workspace { toolchain: "'+version+'", members: ["engine/*", "games/*"] }\n',encoding='utf8')
shutil.copyfile(root/'package.lock',work/'package.lock')
path=work/'engine/platform/desktop.blood';text=path.read_text(encoding='utf8')
definition='''@derive(std.Json)
priv struct HitchFrame {
frame: u64 = 0, tick: u64 = 0, at_ns: u64 = 0, elapsed_ns: u64 = 0,
playing: bool = false, update_ns: u64 = 0, host_ns: u64 = 0,
io_ns: u64 = 0, find_ns: u64 = 0, prepare_ns: u64 = 0, draw_ns: u64 = 0,
submit_ns: u64 = 0, sound_ns: u64 = 0, save_ns: u64 = 0, misses: u64 = 0,
saves: u64 = 0, cues: u64 = 0, waited: Vec<str> = []
}
'''
text=once(text,'priv linear struct Session {',definition+'\npriv linear struct Session {\n    hitch: HitchFrame = HitchFrame {}\n    hitch_frames: Vec<HitchFrame> = []\n    hitch_io_ns: u64 = 0')
text=patch_function(text,'show_frame',lambda f:once(f,'    show(mut s, out) catch', '''    let began = s.platform.now_ns()
let misses = s.gpu.pipeline_misses()
s.hitch = HitchFrame { frame: s.frame, tick: out.tick, at_ns: s.given_ns, elapsed_ns: if s.times.is_empty() { s.frame_ns } else { s.times[s.times.len() - 1] }, playing: out.running && out.tick > 0, update_ns: began - s.given_ns, io_ns: s.hitch_io_ns, saves: out.saves.len(), cues: out.cues.len(), waited: out.waited.clone() }
show(mut s, out) catch''').replace('\n}', '''
s.hitch.host_ns = s.platform.now_ns() - began
s.hitch.misses = s.gpu.pipeline_misses() - misses
s.hitch_frames.push(s.hitch.clone())
if out.last && s.how.dump != "" { write_file("${s.how.dump}.frames.json", std.bytes.of_str(std.json.encode(s.hitch_frames)))? }
}'''))
text=patch_function(text,'next',lambda f:once(f,'    unpack(mut s)?','    let hitch_io = s.platform.now_ns()\n    unpack(mut s)?\n    s.hitch_io_ns = s.platform.now_ns() - hitch_io'))
text=patch_function(text,'show',lambda f:once(once(f,'    sound(mut s, out)','    let hitch_sound = s.platform.now_ns()\n    sound(mut s, out)\n    s.hitch.sound_ns = s.platform.now_ns() - hitch_sound'),'    if !out.saves.is_empty() { keep_saves(mut s, out.saves) }','    if !out.saves.is_empty() { let hitch_save = s.platform.now_ns(); keep_saves(mut s, out.saves); s.hitch.save_ns = s.platform.now_ns() - hitch_save }'))
text=patch_function(text,'draw_canvas',lambda f:once(once(f,'    find_all(mut s, scene)?','    let hitch_find = s.platform.now_ns()\n    find_all(mut s, scene)?\n    s.hitch.find_ns += s.platform.now_ns() - hitch_find'),'    s.renderer.draw(mut s.gpu, mut c, scene, s.canvas)?','    let hitch_draw = s.platform.now_ns()\n    s.renderer.draw(mut s.gpu, mut c, scene, s.canvas)?\n    s.hitch.draw_ns += s.platform.now_ns() - hitch_draw'))
text=patch_function(text,'draw_picture_once',lambda f:once(once(f,'    prepare_pictures(mut s, scene, spatial)?','    let hitch_prepare = s.platform.now_ns()\n    prepare_pictures(mut s, scene, spatial)?\n    s.hitch.prepare_ns += s.platform.now_ns() - hitch_prepare'),'    c.submit()?','    let hitch_submit = s.platform.now_ns()\n    c.submit()?\n    s.hitch.submit_ns += s.platform.now_ns() - hitch_submit'))
path.write_text(text,encoding='utf8')
shutil.copyfile(root/'tools/platform/hitch-native.blood.in',work/'engine/platform/hitch.blood')
layers=work/'engine/platform/platform.blood'
layers.write_text(once(layers.read_text(encoding='utf8'),'InTurn, Careful, gpu.ImmediatePlans','InTurn, Careful, HitchGpu, gpu.ImmediatePlans'),encoding='utf8')
for name,folder,entry in args.game:
    run([args.blood,'build',entry,'--release','-o',str(out/(name+'-native-'+stage+'.exe'))],work,name+'-native-'+stage+'-build.log')
    print('built native',name,flush=True)
def digest(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
manifest={'tag':stage,'toolchain':version,'games':args.game,'sources':{},'executables':{}}
for path in (work/'engine').rglob('*.blood'):
    manifest['sources'][path.relative_to(work).as_posix()]=digest(path)
for name,folder,entry in args.game:
    for path in (work/'games'/name).glob('*.blood'):
        manifest['sources'][path.relative_to(work).as_posix()]=digest(path)
    path=out/(name+'-native-'+stage+'.exe')
    manifest['executables'][path.name]=digest(path)
(out/('native-'+stage+'-sources.json')).write_text(json.dumps(manifest,indent=2),encoding='utf8')
