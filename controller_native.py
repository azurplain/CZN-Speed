"""External-process clock controller. Does not start Frida or inject a library."""
import argparse,contextlib,hashlib,json,math,msvcrt,queue,re,secrets,struct,subprocess,threading,time
from pathlib import Path
import runtime_session as transport
from runtime_session import adb,verify_root,privileged,privileged_bytes,clean_owned,ROOT,ADB,STATE

PACKAGE='com.smilegate.chaoszero.stove.google'
LIB_HASH='0cff265f29c4f3e4be25ae8408602bb632a98e90bba77c158ef6d8c0f726c168'
PROFILES={
    'com.smilegate.chaoszero.stove.google':{
        'name':'global',
        'label':'国际服',
        'lib_hash':'0cff265f29c4f3e4be25ae8408602bb632a98e90bba77c158ef6d8c0f726c168',
        'director_off':0x3d45f70,
    },
    'com.tencent.czn':{
        'name':'cn',
        'label':'国服',
        'lib_hash':'8cefbcf89f42f7a099ba9f2f5733e7d9f5dd1700973e68af00d3e96c06ddf892',
        'director_off':0x3c05128,
    },
}
NATIVE_STATE=ROOT/'runtime-native-state.json'
LOG_PATH=ROOT/'evidence/native-controller.jsonl'
LOG_BACKUP_PATH=ROOT/'evidence/native-controller.prev.jsonl'
LOG_MAX_BYTES=1024*1024
MIN_FACTOR=1.0
MAX_FACTOR=10.0

def replace_with_retry(src,dst,retries=6,delay=0.05):
    for attempt in range(retries):
        try:
            src.replace(dst)
            return
        except PermissionError:
            if attempt==retries-1:raise
            time.sleep(delay)

def validate_factor(value):
    try:val=float(value)
    except (TypeError,ValueError):raise ValueError('Unsupported multiplier') from None
    if not math.isfinite(val) or val<MIN_FACTOR or val>MAX_FACTOR:
        raise ValueError(f'Unsupported multiplier: expected {MIN_FACTOR:g}..{MAX_FACTOR:g}')
    return val

def parse_proc_stat(stat_text):
    if not stat_text or ') ' not in stat_text:return None
    fields=stat_text.rsplit(') ',1)[1].split()
    if len(fields)<20:return None
    try:ppid=int(fields[1])
    except ValueError:return None
    return ppid,fields[19]

def parse_proc_probe(output,expected_start_time):
    text=(output or '').strip()
    if not text:return 'ambiguous',False
    if text=='GONE':return 'gone',None
    if '===' not in text:return 'ambiguous',False
    adj_part,stat_part=text.split('===',1)
    parsed=parse_proc_stat(stat_part.strip())
    if parsed is None:return 'ambiguous',False
    if parsed[1]!=expected_start_time:return 'restarted',None
    try:adj=int(adj_part.strip())
    except ValueError:return 'ambiguous',False
    return ('foreground',True) if adj==0 else ('background',False)

class Controller:
    backend='external'
    def __init__(self):
        self.serial=None;self.process=None;self.owned=None;self.lock=None;self.responses=queue.Queue();self.last_status=None
        self.pid=None;self.start_time=None;self.last_query=None;self._fault_recorded=False;self.log=None
        self.package=PACKAGE;self.profile=PROFILES[PACKAGE];self.android_version='?'
        (ROOT/'evidence').mkdir(exist_ok=True)
        self._open_log()
        self.lock=(ROOT/'controller.lock').open('a+b');self.lock.seek(0);self.lock.write(b'0');self.lock.flush();self.lock.seek(0)
        try:msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('Another speed controller is already running')
        try:self.connect()
        except Exception:self.close();raise

    def _rotate_log_if_needed(self):
        if LOG_PATH.exists() and LOG_PATH.stat().st_size>=LOG_MAX_BYTES:
            if self.log and not self.log.closed:
                self.log.close();self.log=None
            replace_with_retry(LOG_PATH,LOG_BACKUP_PATH)

    def _open_log(self):
        self._rotate_log_if_needed()
        self.log=LOG_PATH.open('a',encoding='utf-8')

    def record(self,event,data):
        if not self.log or self.log.closed:return
        self.log.write(json.dumps({'time':time.time(),'event':event,'data':data},ensure_ascii=False)+'\n');self.log.flush()
        if LOG_PATH.exists() and LOG_PATH.stat().st_size>=LOG_MAX_BYTES:
            self._open_log()

    def record_fault(self,reason,detail=''):
        if self._fault_recorded:return
        self._fault_recorded=True
        self.record('fault',{'reason':reason,'detail':str(detail),'pid':self.pid,'serial':self.serial,'last_query':self.last_query})

    def save(self):
        temp=NATIVE_STATE.with_suffix('.tmp')
        temp.write_text(json.dumps(self.owned),encoding='utf-8')
        try:replace_with_retry(temp,NATIVE_STATE)
        except Exception:
            with contextlib.suppress(OSError):temp.unlink(missing_ok=True)
            raise

    def resolve_game_process(self,package=None):
        pkg=package or getattr(self,'package',PACKAGE)
        pids_raw=adb('shell','pidof',pkg,timeout=4,check=False).strip()
        pids=[int(token) for token in pids_raw.split() if token.isdigit() and int(token)>1]
        if not pids:raise RuntimeError('Open the game in selected MuMu instance first')
        pid_set=set(pids)
        stats={}
        for pid in pids:
            parsed=parse_proc_stat(privileged('cat',f'/proc/{pid}/stat',check=False))
            if parsed:stats[pid]=parsed
        roots=[pid for pid,(ppid,_) in stats.items() if ppid not in pid_set] or list(stats.keys())
        loaded=[]
        for pid in roots:
            maps=privileged('cat',f'/proc/{pid}/maps',check=False)
            line=next((l for l in maps.splitlines() if '/libssr.so' in l and l.split()[2]=='00000000'),None)
            if line:loaded.append((pid,stats[pid][1],maps,line))
        if not loaded:raise RuntimeError('Engine not loaded yet')
        if len(loaded)>1:raise RuntimeError('Multiple game main processes detected; restart the game and retry')
        return loaded[0]

    def connect(self):
        self.serial=transport.detect_target_instance(list(PROFILES.keys()))
        self.instance_index=transport.INSTANCE_INDEX
        self.android_version=transport.ANDROID_VERSION or '?'
        self.package=transport.TARGET_PACKAGE or PACKAGE
        self.profile=PROFILES[self.package]
        self.region_label=self.profile['label']
        verify_root()
        for ledger in [STATE,NATIVE_STATE]:
            if ledger.exists():
                old=json.loads(ledger.read_text(encoding='utf-8'))
                if old.get('serial') != self.serial:
                    raise RuntimeError('Recovery ledger has a different or unknown instance; resolve it before starting: '+str(ledger))
                clean_owned(old);ledger.unlink()
        package=adb('shell','dumpsys','package',self.package)
        version=re.search(r'versionName=([^\s]+)',package)
        self.game_version=version.group(1) if version else 'unknown'
        self.pid,self.start_time,maps,line=self.resolve_game_process(self.package)
        self.base=line.split('-')[0]
        engine_hash=privileged('sha256sum',line.split()[-1]).split()[0].lower()
        expected_hash=self.profile['lib_hash']
        self.record('compatibility',{'region':self.profile['name'],'package':self.package,'android_version':self.android_version,'game_version':self.game_version,'engine_sha256':engine_hash,'supported':engine_hash==expected_hash})
        if engine_hash!=expected_hash:
            raise RuntimeError(f'{self.region_label} {self.game_version}: engine layout is not validated (SHA-256 {engine_hash}). No helper deployed; this engine requires separate adaptation.')
        directory='/data/local/tmp/czn-session-'+secrets.token_hex(12)
        binary=directory+'/cx-'+secrets.token_hex(6)
        self.owned={'directory':directory,'binary':binary,'pid':None,'port':None,'serial':self.serial,'stage':'/data/local/tmp/czn-stage-'+secrets.token_hex(12)};self.save()
        local=ROOT/'tools/native-clock'
        expected=(ROOT/'tools/native-clock.sha256').read_text(encoding='ascii').strip()
        with local.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        if digest!=expected:raise RuntimeError('Helper checksum mismatch')
        transport.stage_helper(local,self.owned)
        self.process=subprocess.Popen(transport.su_command(transport.shlex.join([binary,str(self.pid),self.base,self.profile['name']])),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW)
        def reader():
            for line in self.process.stdout:self.responses.put(line)
            self.responses.put(None)
        threading.Thread(target=reader,daemon=True).start()
        initial=self.response();self.owned['pid']=initial['helper_pid'];self.save()
        self.record('connected',{'pid':self.pid,'region':self.profile['name'],'package':self.package,'android_version':self.android_version,'backend':'external-process-vm','frida_named_maps_before':sum('frida' in l.lower() for l in maps.splitlines()),'helper_sha256':digest})

    def response(self):
        try:line=self.responses.get(timeout=5)
        except queue.Empty:
            self.record_fault('helper_timeout','Helper response timed out')
            self.emergency_restore()
            raise RuntimeError('Helper timeout; recovery attempted') from None
        if line is None:
            detail=self.process.stderr.read() if self.process.poll() is not None else ''
            self.record_fault('helper_exited',detail)
            self.emergency_restore()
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
            director=struct.unpack('<Q',read_bytes(int(self.base,16)+self.profile['director_off'],8))[0]
            start,end=struct.unpack('<QQ',read_bytes(director+0xd8,16))
            if end<start or (end-start)%8 or not 1<=(end-start)//8<=256:return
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
        except (BrokenPipeError,OSError) as e:
            self.record_fault('helper_disconnected',str(e))
            self.emergency_restore()
            raise RuntimeError('External helper disconnected; recovery attempted') from None
        return self.response()

    def probe_foreground(self):
        probe_cmd=f'if [ -r /proc/{self.pid}/stat ] && [ -r /proc/{self.pid}/oom_score_adj ]; then cat /proc/{self.pid}/oom_score_adj; echo ===; cat /proc/{self.pid}/stat; else echo GONE; fi'
        started_at=time.time()
        try:
            output=adb('shell',probe_cmd,timeout=4)
        except Exception as e:
            err_text=str(e).lower()
            if self.serial and ('not found' in err_text or 'daemon not running' in err_text):
                with contextlib.suppress(Exception):transport.run([transport.ADB,'connect',self.serial],timeout=4)
                try:
                    output=adb('shell',probe_cmd,timeout=4)
                    self.record('adb_reconnected',{'serial':self.serial,'initial_error':str(e)})
                except Exception as retry_err:
                    ended_at=time.time()
                    self.last_query={'command':'procfs_foreground_probe','started_at':started_at,'ended_at':ended_at,'duration_ms':round((ended_at-started_at)*1000,1),'status':'error','detail':str(retry_err)}
                    self.record_fault('probe_error',str(retry_err))
                    raise
            else:
                ended_at=time.time()
                self.last_query={'command':'procfs_foreground_probe','started_at':started_at,'ended_at':ended_at,'duration_ms':round((ended_at-started_at)*1000,1),'status':'error','detail':str(e)}
                self.record_fault('probe_error',str(e))
                raise
        ended_at=time.time()
        status,active=parse_proc_probe(output,self.start_time)
        self.last_query={'command':'procfs_foreground_probe','started_at':started_at,'ended_at':ended_at,'duration_ms':round((ended_at-started_at)*1000,1),'status':status,'detail':'' if active is not None else output.strip()[:160]}
        if status in ('gone','restarted'):
            self.record_fault('game_process_'+status,f'pid={self.pid}')
            raise RuntimeError('Game process exited or restarted; external control stopped')
        return bool(active)

    def heartbeat(self):
        active=self.probe_foreground()
        return self.request('H '+str(int(active)))

    def factor(self,value):
        val=validate_factor(value)
        result=self.request(f'F {val:g}');self.record('factor',result);return result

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
            if self.log and not self.log.closed:
                self.log.close()

def main():
    from gui import gui,exercise
    parser=argparse.ArgumentParser();parser.add_argument('--test',type=validate_factor);parser.add_argument('--seconds',type=float,default=8)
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
