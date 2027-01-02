import copy,unittest
from frame_pairs import validate_run,validate_quality,summarise_pairs

def run(scene='lamps',turn=0):
    rows=[]
    for width,height in ([(1920,1080)] if scene=='lamps' else [(1280,720),(1920,1080)]):
        for variant in (['old','new'] if turn%2==0 else ['new','old']):
            rows.append(dict(variant=variant,width=width,height=height,canvas=[width,height],failed=False,stopped=False,errors=[],problems=[],samples=[dict(at=i*16,cpu=2,basic=True,guarded=False) for i in range(60)],frameCounts=[dict(bindGroups=2,writeBuffer=1,writeBytes=256) for _ in range(60)],counts=dict(bindGroups=120,writeBuffer=60,writeBytes=15360),pageMs=2,cpuLoad=10))
    return dict(status='PASS',scene=scene,turn=turn,rows=rows,order=[r['variant'] for r in rows],hashes=dict(before='old',candidate='new',wasm=scene))

class Pairs(unittest.TestCase):
    def test_complete_repeats(self):
        self.assertEqual(len(summarise_pairs([run(n,t) for n in ['lamps','sea'] for t in range(3)])),3)
    def test_missing_and_loading_frames_refused(self):
        for change in ['missing','loading','guarded']:
            r=run()
            if change=='missing':r['rows'][0]['samples'].pop()
            else:r['rows'][0]['samples'][0][{'loading':'basic','guarded':'guarded'}[change]]=change=='guarded'
            with self.assertRaises(AssertionError):validate_run(r)
    def test_per_frame_counts_reconcile(self):
        r=run();r['rows'][0]['frameCounts'][0]['writeBytes']+=4
        with self.assertRaises(AssertionError):validate_run(r)
    def test_size_and_pair_controls(self):
        for change in ['size','variant']:
            r=run()
            if change=='size':r['rows'][0]['canvas'][0]=1280
            else:r['rows'][0]['variant']='new';r['order'][0]='new'
            with self.assertRaises(AssertionError):validate_run(r)
    def test_mixed_hashes_and_missing_turn_refused(self):
        for change in ['candidate','wasm','turn']:
            runs=[run(n,t) for n in ['lamps','sea'] for t in range(3)]
            if change=='turn':runs[-1]['turn']=1
            else:runs[-1]['hashes'][change]='different'
            with self.assertRaises(AssertionError):summarise_pairs(runs)
    def test_quality_must_change_the_actual_target(self):
        rows=[]
        for pair in range(3):
            for choice in (['fast','native'] if pair%2 else ['native','fast']):
                row=copy.deepcopy(run()['rows'][0]);row.update(pair=pair,choice=choice)
                row['counts']['solidPixels:'+('960x540' if choice=='fast' else '1920x1080')]=60;rows.append(row)
        data=dict(status='PASS',rows=rows);validate_quality(data)
        bad=copy.deepcopy(data);bad['rows'][1]['counts'].pop('solidPixels:960x540');bad['rows'][1]['counts']['solidPixels:1920x1080']=60
        with self.assertRaises((AssertionError,KeyError)):validate_quality(bad)

if __name__=='__main__':unittest.main()
