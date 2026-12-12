"""External-process clock controller. Does not start Frida or inject a library."""
import argparse,contextlib,hashlib,json,msvcrt,queue,re,secrets,struct,subprocess,threading,time
from pathlib import Path
import runtime_session as transport
from runtime_session import adb,verify_root,privileged,privileged_bytes,clean_owned,ROOT,ADB,STATE

PACKAGE='com.smilegate.chaoszero.stove.google'
LIB_HASH='0cff265f29c4f3e4be25ae8408602bb632a98e90bba77c158ef6d8c0f726c168'
NATIVE_STATE=ROOT/'runtime-native-state.json'

class Controller:
    backend='external'
    def __init__(self):
        self.serial=None;self.process=None;self.owned=None;self.lock=None;self.responses=queue.Queue();self.last_status=None
        (ROOT/'evidence').mkdir(exist_ok=True)
        self.log=(ROOT/'evidence/native-controller.jsonl').open('a',encoding='utf-8')
        self.lock=(ROOT/'controller.lock').open('a+b');self.lock.seek(0);self.lock.write(b'0');self.lock.flush();self.lock.seek(0)
        try:msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('Another speed controller is already running')
        try:self.connect()
        except Exception:self.close();raise

    def record(self,event,data):
        self.log.write(json.dumps({'time':time.time(),'event':event,'data':data},ensure_ascii=False)+'\n');self.log.flush()

    def save(self):
        temp=NATIVE_STATE.with_suffix('.tmp');temp.write_text(json.dumps(self.owned),encoding='utf-8');temp.replace(NATIVE_STATE)

    def connect(self):
        self.serial=transport.detect_target_instance(PACKAGE)
        self.instance_index=transport.INSTANCE_INDEX
        verify_root()
        for ledger in [STATE,NATIVE_STATE]:
            if ledger.exists():
                old=json.loads(ledger.read_text(encoding='utf-8'))
                if old.get('serial') != self.serial:
                    raise RuntimeError('Recovery ledger has a different or unknown instance; resolve it before starting: '+str(ledger))
                clean_owned(old);ledger.unlink()
        package=adb('shell','dumpsys','package',PACKAGE)
        version=re.search(r'versionName=([^\s]+)',package)
        self.game_version=version.group(1) if version else 'unknown'
        activity=adb('shell','dumpsys','activity','activities')
        match=re.search(r'app=ProcessRecord\{\S+ (\d+):'+re.escape(PACKAGE)+r'/',activity)
        if not match:raise RuntimeError('Open the game in selected MuMu instance first')
        self.pid=int(match.group(1));self.start_time=privileged('cat',f'/proc/{self.pid}/stat').rsplit(') ',1)[1].split()[19]
        maps=privileged('cat',f'/proc/{self.pid}/maps')
        line=next((l for l in maps.splitlines() if '/libssr.so' in l and l.split()[2]=='00000000'),None)
        if not line:raise RuntimeError('Engine not loaded yet')
        self.base=line.split('-')[0]
        engine_hash=privileged('sha256sum',line.split()[-1]).split()[0].lower()
        self.record('compatibility',{'game_version':self.game_version,'engine_sha256':engine_hash,'supported':engine_hash==LIB_HASH})
        if engine_hash!=LIB_HASH:
            raise RuntimeError(f'Game {self.game_version}: engine layout is not validated (SHA-256 {engine_hash}). No helper deployed; this engine requires separate adaptation.')
        directory='/data/local/tmp/czn-session-'+secrets.token_hex(12)
        binary=directory+'/cx-'+secrets.token_hex(6)
        self.owned={'directory':directory,'binary':binary,'pid':None,'port':None,'serial':self.serial,'stage':'/data/local/tmp/czn-stage-'+secrets.token_hex(12)};self.save()
        local=ROOT/'tools/native-clock'
        expected=(ROOT/'tools/native-clock.sha256').read_text(encoding='ascii').strip()
        with local.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        if digest!=expected:raise RuntimeError('Helper checksum mismatch')
        transport.stage_helper(local,self.owned)
        self.process=subprocess.Popen(transport.su_command(transport.shlex.join([binary,str(self.pid),self.base])),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW)
        def reader():
            for line in self.process.stdout:self.responses.put(line)
            self.responses.put(None)
        threading.Thread(target=reader,daemon=True).start()
        initial=self.response();self.owned['pid']=initial['helper_pid'];self.save()
        self.record('connected',{'pid':self.pid,'backend':'external-process-vm','frida_named_maps_before':sum('frida' in l.lower() for l in maps.splitlines()),'helper_sha256':digest})

    def response(self):
        try:line=self.responses.get(timeout=5)
        except queue.Empty:
            self.emergency_restore()
            raise RuntimeError('Helper timeout; recovery attempted') from None
        if line is None:
            self.emergency_restore()
            detail=self.process.stderr.read() if self.process.poll() is not None else ''
            raise RuntimeError('External helper exited: '+detail)
        result=json.loads(line)
        if 'schedulers' in result:self.last_status=result
        return result

    def emergency_restore(self):
        if not self.last_status:return
        try:
            stat=privileged('cat',f'/proc/{self.pid}/stat',check=False)
            if not stat or stat.rsplit(') ',1)[1].split()[19]!=self.start_time:return
            def read_bytes(position,size):
                return privileged_bytes('dd',f'if=/proc/{self.pid}/mem',f'bs={size}',f'skip={position}','count=1','iflag=skip_bytes','status=none')
            director=struct.unpack('<Q',read_bytes(int(self.base,16)+0x3d45f70,8))[0]
            start,end=struct.unpack('<QQ',read_bytes(director+0xd8,16))
            if end<start or (end-start)%8 or not 1<=(end-start)//8<=64:return
            live=set(struct.unpack('<'+'Q'*((end-start)//8),read_bytes(start,end-start)))
            restored=0
            for item in self.last_status['schedulers']:
                if item['scale']==item['base'] or int(item['address'],16) not in live:continue
                position=int(item['address'],16)+0x38
                data=read_bytes(position,4)
                if len(data)==4 and abs(struct.unpack('<f',data)[0]-item['scale'])<.0001:
                    privileged_bytes('dd',f'of=/proc/{self.pid}/mem','bs=4',f'seek={position}','count=1','oflag=seek_bytes','conv=notrunc','status=none',input=struct.pack('<f',item['base']))
                    restored+=1
            self.record('emergency_restore',{'restored':restored})
        except Exception as e:self.record('emergency_restore_error',str(e))

    def request(self,command):
        try:self.process.stdin.write(command+'\n');self.process.stdin.flush()
        except (BrokenPipeError,OSError):
            self.emergency_restore()
            raise RuntimeError('External helper disconnected; recovery attempted') from None
        return self.response()

    def heartbeat(self):
        activity=adb('shell','dumpsys','activity','activities',timeout=4)
        active=any(PACKAGE in line for line in activity.splitlines() if 'topResumedActivity=' in line)
        return self.request('H '+str(int(active)))

    def factor(self,value):
        if value not in [1,1.5,2]:raise ValueError('Unsupported multiplier')
        result=self.request('F '+str(value));self.record('factor',result);return result

    def close(self):
        try:
            if self.process:
                if self.process.poll() is None:
                    try:self.record('restored',self.request('Q'))
                    except Exception as e:self.record('restore_error',str(e))
                    with contextlib.suppress(Exception):self.process.stdin.close()
                    try:self.process.wait(timeout=3)
                    except subprocess.TimeoutExpired:self.process.terminate()
                for stream in [self.process.stdin,self.process.stdout,self.process.stderr]:
                    with contextlib.suppress(Exception):stream.close()
            if self.owned:
                clean_owned(self.owned)
                if NATIVE_STATE.exists():NATIVE_STATE.unlink()
                self.record('runtime_removed',True)
        finally:
            if self.lock:
                with contextlib.suppress(Exception):self.lock.seek(0);msvcrt.locking(self.lock.fileno(),msvcrt.LK_UNLCK,1)
                self.lock.close()
            self.log.close()

def main():
    from gui import gui,exercise
    parser=argparse.ArgumentParser();parser.add_argument('--test',type=float,choices=[1,1.5,2]);parser.add_argument('--seconds',type=float,default=8)
    args=parser.parse_args();c=Controller()
    try:
        if args.test is None:gui(c)
        else:exercise(c,args.test,args.seconds)
    finally:c.close()

if __name__=='__main__':
    try:main()
    except Exception as e:
        (ROOT/'evidence/native-last-error.txt').write_text(str(e),encoding='utf-8')
        import sys
        if '--test' not in sys.argv:
            import tkinter as tk
            from tkinter import messagebox
            w=tk.Tk();w.withdraw();messagebox.showerror('外部倍速控制启动失败',str(e));w.destroy()
        raise
