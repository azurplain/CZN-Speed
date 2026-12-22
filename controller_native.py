"""External-process clock controller. Does not start Frida or inject a library."""
import argparse,contextlib,hashlib,json,math,msvcrt,queue,re,secrets,struct,subprocess,tempfile,threading,time
from pathlib import Path
import engine_layout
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
        'sched_off':0xd8,
        'ts_off':0x38,
    },
    'com.tencent.czn':{
        'name':'cn',
        'label':'国服',
        'lib_hash':'8cefbcf89f42f7a099ba9f2f5733e7d9f5dd1700973e68af00d3e96c06ddf892',
        'director_off':0x3c05128,
        'sched_off':0xd8,
        'ts_off':0x38,
    },
}
LAYOUT_CACHE_PATH=ROOT/'evidence/engine-layout-cache.json'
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
    def __init__(self,auto_connect=True):
        self.serial=None;self.process=None;self.owned=None;self.lock=None;self.responses=queue.Queue();self.last_status=None
        self.pid=None;self.start_time=None;self.last_query=None;self._fault_recorded=False;self.log=None
        self.package=PACKAGE;self.profile=PROFILES[PACKAGE];self.android_version='?';self.instance_index='?';self.game_version='--'
        self.region_label=self.profile['label'];self.layout=None;self.layout_mode='builtin';self.connected=False
        (ROOT/'evidence').mkdir(exist_ok=True)
        self._open_log()
        self.lock=(ROOT/'controller.lock').open('a+b');self.lock.seek(0);self.lock.write(b'0');self.lock.flush();self.lock.seek(0)
        try:msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('Another speed controller is already running')
        if auto_connect:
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

    def resolve_engine_spec(self,remote_lib_path,engine_hash):
        if engine_hash==self.profile['lib_hash']:
            self.layout={'director_off':self.profile['director_off'],'sched_off':self.profile['sched_off'],'ts_off':self.profile['ts_off']}
            self.layout_mode='builtin'
            return self.profile['name']
        cache=engine_layout.load_layout_cache(LAYOUT_CACHE_PATH)
        cached=cache.get(engine_hash)
        if isinstance(cached,dict) and all(k in cached for k in ('director_off','sig_off','sig','sched_off','scene_off','scale_off','ts_off','tag_off','children_off','name_off')):
            self.layout=cached;self.layout_mode='cached'
            return engine_layout.format_auto_spec(self.package,cached)
        with tempfile.TemporaryDirectory() as tmp:
            local_so=Path(tmp)/'libssr.so'
            adb('pull',remote_lib_path,str(local_so),timeout=30)
            try:
                layout=engine_layout.resolve_libssr_layout(local_so)
            except Exception as e:
                raise RuntimeError(f'{self.region_label} {self.game_version} 引擎偏移已变化，无法自动定位（{e}），已中止启动以防误写内存。SHA-256: {engine_hash}') from e
        cache[engine_hash]=layout
        with contextlib.suppress(Exception):engine_layout.save_layout_cache(LAYOUT_CACHE_PATH,cache)
        self.layout=layout;self.layout_mode='auto'
        return engine_layout.format_auto_spec(self.package,layout)

    def connect(self):
        self.detach()
        self.responses=queue.Queue();self.last_status=None;self._fault_recorded=False;self.last_query=None
        try:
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
            remote_lib=line.split()[-1]
            engine_hash=privileged('sha256sum',remote_lib).split()[0].lower()
            helper_profile=self.resolve_engine_spec(remote_lib,engine_hash)
            self.record('compatibility',{'region':self.profile['name'],'package':self.package,'android_version':self.android_version,'game_version':self.game_version,'engine_sha256':engine_hash,'layout_mode':self.layout_mode,'supported':True})
            directory='/data/local/tmp/czn-session-'+secrets.token_hex(12)
            binary=directory+'/cx-'+secrets.token_hex(6)
            self.owned={'directory':directory,'binary':binary,'pid':None,'port':None,'serial':self.serial,'stage':'/data/local/tmp/czn-stage-'+secrets.token_hex(12)};self.save()
            local=ROOT/'tools/native-clock'
            expected=(ROOT/'tools/native-clock.sha256').read_text(encoding='ascii').strip()
            with local.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
            if digest!=expected:raise RuntimeError('Helper checksum mismatch')
            transport.stage_helper(local,self.owned)
            self.process=subprocess.Popen(transport.su_command(transport.shlex.join([binary,str(self.pid),self.base,helper_profile])),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1,creationflags=subprocess.CREATE_NO_WINDOW)
            def reader():
                for line in self.process.stdout:self.responses.put(line)
                self.responses.put(None)
            threading.Thread(target=reader,daemon=True).start()
            initial=self.response();self.owned['pid']=initial['helper_pid'];self.save()
            self.connected=True
            self.record('connected',{'pid':self.pid,'region':self.profile['name'],'package':self.package,'android_version':self.android_version,'layout_mode':self.layout_mode,'backend':'external-process-vm','frida_named_maps_before':sum('frida' in l.lower() for l in maps.splitlines()),'helper_sha256':digest})
        except Exception:
            self.detach()
            raise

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
            layout=self.layout or self.profile
            director=struct.unpack('<Q',read_bytes(int(self.base,16)+layout['director_off'],8))[0]
            start,end=struct.unpack('<QQ',read_bytes(director+layout.get('sched_off',0xd8),16))
            if end<start or (end-start)%8 or not 1<=(end-start)//8<=256:return
            live=set(struct.unpack('<'+'Q'*((end-start)//8),read_bytes(start,end-start)))
            restored=0
            ts_off=layout.get('ts_off',0x38)
            for item in self.last_status['schedulers']:
                if item['scale']==item['base'] or int(item['address'],16) not in live:continue
                position=int(item['address'],16)+ts_off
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

    def set_guard(self,enabled):
        result=self.request('G '+str(int(bool(enabled))));self.record('guard',{'enabled':bool(enabled)});return result

    def detach(self):
        self.connected=False
        if self.process:
            if self.process.poll() is None:
                try:self.record('restored',self.request('Q'))
                except Exception as e:self.record('restore_error',str(e))
                with contextlib.suppress(Exception):self.process.stdin.close()
                try:self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:self.process.terminate()
            for stream in [self.process.stdin,self.process.stdout,self.process.stderr]:
                with contextlib.suppress(Exception):stream.close()
            self.process=None
        if self.owned:
            with contextlib.suppress(Exception):clean_owned(self.owned)
            if NATIVE_STATE.exists():
                with contextlib.suppress(OSError):NATIVE_STATE.unlink()
            self.owned=None
            self.record('runtime_removed',True)

    def close(self):
        try:
            self.detach()
        finally:
            if self.lock:
                with contextlib.suppress(Exception):self.lock.seek(0);msvcrt.locking(self.lock.fileno(),msvcrt.LK_UNLCK,1)
                self.lock.close();self.lock=None
            if self.log and not self.log.closed:
                self.log.close()

def main():
    from gui import gui,exercise
    parser=argparse.ArgumentParser();parser.add_argument('--test',type=validate_factor);parser.add_argument('--seconds',type=float,default=8);parser.add_argument('--adb',type=str,default='')
    args=parser.parse_args()
    if args.adb:transport.save_custom_adb(args.adb)
    c=Controller(auto_connect=(args.test is not None))
    try:
        if args.test is None:gui(c)
        else:exercise(c,args.test,args.seconds)
    finally:c.close()

def _prompt_mumu_dir_and_retry(err_msg):
    import tkinter as tk
    from tkinter import filedialog, messagebox
    w=tk.Tk();w.withdraw()
    try:
        ask=messagebox.askyesno(
            '外部倍速控制启动失败',
            f'{err_msg}\n\n如果您的 MuMu 安装在自定义目录，是否现在手动选择 MuMu 安装目录（或 adb.exe）并重试？'
        )
        if not ask:return False
        picked=filedialog.askdirectory(title='请选择 MuMu 安装目录（例如 MuMuPlayer 或 nx_main / shell 目录）')
        if not picked:return False
        try:
            saved=transport.save_custom_adb(picked)
            messagebox.showinfo('已保存 MuMu 路径',f'已定位到：\n{saved}\n\n正在重新连接...')
            return True
        except Exception as save_err:
            messagebox.showerror('路径无效',str(save_err))
            return False
    finally:
        w.destroy()

def _launch_magisk_helper():
    script=ROOT/'tools'/'Run-MagiskSetup.ps1'
    if not script.exists():return False
    import i18n
    subprocess.Popen(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-NoExit','-File',str(script),'-Lang',i18n.load_language()],creationflags=subprocess.CREATE_NEW_CONSOLE)
    return True

if __name__=='__main__':
    import sys
    try:main()
    except Exception as e:
        (ROOT/'evidence/native-last-error.txt').write_text(str(e),encoding='utf-8')
        if '--test' not in sys.argv:
            msg=str(e)
            if ('No running MuMu' in msg or 'Unable to enumerate ADB' in msg or 'WinError 2' in msg) and _prompt_mumu_dir_and_retry(msg):
                try:main();sys.exit(0)
                except Exception as e2:
                    (ROOT/'evidence/native-last-error.txt').write_text(str(e2),encoding='utf-8')
                    e=e2;msg=str(e2)
            import tkinter as tk
            from tkinter import messagebox
            w=tk.Tk();w.withdraw()
            if 'Root (su) unavailable' in msg:
                if messagebox.askyesno('未检测到 Root / Magisk',f'{msg}\n\n如果刚更新了 MuMu 导致 Magisk 失效，是否现在启动「一键修复 Magisk」工具（自动配置 ADB 与桥接 IP）？'):
                    _launch_magisk_helper()
            else:
                messagebox.showerror('外部倍速控制启动失败',str(e))
            w.destroy()
        raise
