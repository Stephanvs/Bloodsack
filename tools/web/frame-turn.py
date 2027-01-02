"""CPU-load record for one already-coordinated browser or native turn.

Run with card.py outside this wrapper. The output prefix owns both result files.
python tools/web/frame-turn.py OUTPUT -- COMMAND ARGS...
"""
import ctypes,json,subprocess,sys,time,threading,os
from pathlib import Path
from frame_clocks import ClockLog

def cpu():
    values=[ctypes.c_ulonglong() for _ in range(3)]
    if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(v) for v in values)):raise OSError('GetSystemTimes failed')
    return [v.value for v in values]

prefix=Path(sys.argv[1]);assert sys.argv[2]=='--'
prefix.parent.mkdir(parents=True,exist_ok=True)
command=sys.argv[3:]
if Path(command[0]).exists():command[0]=str(Path(command[0]).resolve())
clocks=ClockLog() if os.environ.get('FRAME_COST_GPU_CLOCKS')=='1' else None
before=cpu();began=time.perf_counter();marks={};errors=[]
process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
def read_errors():
    for line in process.stderr:
        if line.strip() in ('FRAME_COST_BEGIN','FRAME_COST_END'):marks[line.strip()]=cpu()
        else:errors.append(line)
reader=threading.Thread(target=read_errors);reader.start()
stdout=process.stdout.read();code=process.wait();reader.join()
seconds=time.perf_counter()-began;after=cpu()
idle,kernel,user=[b-a for a,b in zip(before,after)]
load=(1-idle/(kernel+user))*100
record={'exit':code,'seconds':seconds,'turn_cpu_percent':load}
if clocks:record['clocks']=clocks.close()
if len(marks)==2:
    a,b=marks['FRAME_COST_BEGIN'],marks['FRAME_COST_END'];i,k,u=[y-x for x,y in zip(a,b)]
    record['measured_cpu_percent']=(1-i/(k+u))*100
prefix.with_suffix('.turn.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
native=False
if code==0:
    try:
        value=json.loads(stdout)
        if isinstance(value.get('frames'),list):
            native=True
            prefix.with_suffix('.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
            import statistics
            print(json.dumps({'status':'PASS','native':True,'size':[value['width'],value['height']],'cpu_median':statistics.median(v['cpu_ms'] for v in value['frames']),'render_proxy_median':statistics.median(value['repeated_draw_ms'])}))
    except json.JSONDecodeError:pass
if not native:print(stdout.strip())
print(''.join(errors).strip(),file=sys.stderr)
shown={key:value for key,value in record.items() if key!='clocks'}
if clocks:shown['clock_samples']=len(record['clocks']['samples']);shown['clock_errors']=record['clocks']['errors']
print('TURN '+json.dumps(shown),flush=True)
raise SystemExit(code)
