import copy,unittest
from frame_results import browser,native

def sample():
    phase={'samples':[{'basic':True,'cpu':1.0} for _ in range(60)],'failed':False,'stopped':False,'errors':[],'problems':[],'gpu':[1.0]*60,'submissions':[1]*60,'gpuSkipped':0}
    return {'status':'PASS','cpu':copy.deepcopy(phase),'gpu':copy.deepcopy(phase),'width':1280,'height':720,'picture':{'canvas':[1280,720]},'ready':{'features':['timestamp-query']},'baseline':False,'cpuLoadPercent':25}

class Results(unittest.TestCase):
    def test_complete_real_picture_is_accepted(self):browser(sample())
    def test_profiled_costs_stay_out_of_the_baseline(self):
        value=sample();value['instrumented']=True
        with self.assertRaises(AssertionError):browser(value)
    def test_loading_or_diagnostics_are_refused(self):
        for field in ['basic','guarded','errors','problems','stopped']:
            value=sample()
            if field=='basic':value['cpu']['samples'][3][field]=False
            elif field=='guarded':value['cpu']['samples'][3][field]=True
            else:value['cpu'][field]=True if field=='stopped' else ['fault']
            with self.assertRaises(AssertionError):browser(value)
    def test_query_holes_and_exhaustion_are_refused(self):
        for field in ['submissions','gpuSkipped','gpu']:
            value=sample()
            if field=='submissions':value['gpu'][field][5]=0
            elif field=='gpuSkipped':value['gpu'][field]=1
            else:value['gpu'][field].pop()
            with self.assertRaises(AssertionError):browser(value)
    def test_native_needs_the_entire_cpu_and_proxy_window(self):
        value={'frames':[{}]*60,'repeated_draw_ms':[1]*5,'problems':[]};native(value)
        value['frames'].pop()
        with self.assertRaises(AssertionError):native(value)
    def test_native_pair_dimensions_cannot_be_swapped(self):
        value={'frames':[{}]*60,'repeated_draw_ms':[1]*5,'problems':[],'width':1280,'height':720}
        native(value,(1280,720))
        with self.assertRaises(AssertionError):native(value,(1920,1080))

if __name__=='__main__':unittest.main()
