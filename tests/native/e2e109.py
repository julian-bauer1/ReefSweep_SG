import os,subprocess,sys,types,tempfile,io,contextlib,pathlib,zipfile
base=pathlib.Path.cwd()
sys.path.insert(0,str(base))
from scripts import test109 as app
class Stub:
    def __init__(self,*a,**kw):self.mode=1
    def open(self):pass
    def close(self):pass
    def reset_input_buffer(self):pass
    def write(self,b):
        cmd=b.decode().strip().split()
        if cmd[0]=='help':self.f=io.BytesIO(b'SGbench 1.0.9 | OK\nREADY\n')
        if cmd[0]=='check':self.f=io.BytesIO(b'CHECK OK\nstage=OK GSTAT=0x00\nREADY\n')
        if cmd[0]=='trial':
            self.f=io.BytesIO(subprocess.check_output([base/'build/native/t109',*cmd[1:],str(self.mode)]))
            self.f.readline();self.f.readline();self.f.readline()
            self.mode=0
    def readline(self,n):return self.f.readline(n)
sys.modules['serial']=types.SimpleNamespace(Serial=Stub)
app.time.sleep=lambda s:None
app.ask=lambda s,a: 'r' if a=='n r' else '3' if '3' in a else a[0]
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    with contextlib.redirect_stdout(io.StringIO()):assert app.main()==0
    z=zipfile.ZipFile(next(pathlib.Path('logs').glob('*.zip')))
    assert len(z.namelist())==3 and len(z.read('summary.csv').splitlines())==36
    assert b'FREE_LOAD' in z.read('summary.csv') and b'CANDIDATE' in z.read('summary.csv')
    os.chdir(base)
print('PASS: full script with injected early free stop, continuation and ZIP')
