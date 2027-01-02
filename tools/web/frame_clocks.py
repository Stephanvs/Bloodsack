"""Optional read-only GPU clock and power samples beside one card turn."""
import csv,datetime,shutil,subprocess,threading

def parse_clock(line):
    fields=next(csv.reader([line],skipinitialspace=True))
    assert len(fields)==7,line
    at=datetime.datetime.strptime(fields[0],'%Y/%m/%d %H:%M:%S.%f').astimezone().timestamp()*1000
    def number(text):
        try:return float(text)
        except ValueError:return None
    return {'at':at,'state':fields[1],**dict(zip(['graphics_mhz','sm_mhz','memory_mhz','watts','gpu_percent'],map(number,fields[2:])))}

class ClockLog:
    def __init__(self):
        executable=shutil.which('nvidia-smi')
        if not executable:raise FileNotFoundError('nvidia-smi is unavailable')
        self.samples=[];self.errors=[]
        self.process=subprocess.Popen([executable,'--query-gpu=timestamp,pstate,clocks.current.graphics,clocks.current.sm,clocks.current.memory,power.draw,utilization.gpu','--format=csv,noheader,nounits','-lms','200'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        def read():
            for line in self.process.stdout:
                try:self.samples.append(parse_clock(line.strip()))
                except (AssertionError,ValueError) as error:self.errors.append(str(error))
        self.reader=threading.Thread(target=read);self.reader.start()
    def close(self):
        if self.process.poll() is None:self.process.terminate()
        self.process.wait(timeout=5);self.reader.join(timeout=5)
        error=self.process.stderr.read().strip()
        if error:self.errors.append(error)
        self.process.stdout.close();self.process.stderr.close()
        return {'interval_ms':200,'samples':self.samples,'errors':self.errors}
