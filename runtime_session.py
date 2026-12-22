"""ADB discovery and owned runtime cleanup for MuMu 12/15 (Global & CN)."""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
MUMU_CANDIDATE_DIRS=[
    Path(r'C:\Program Files\Netease\MuMuPlayer\nx_main'),
    Path(r'C:\Program Files\Netease\MuMu\nx_main'),
    Path(r'C:\Program Files\Netease\MuMuPlayer-12.0\shell'),
    Path(r'C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell'),
    Path(r'C:\Program Files\Netease\MuMuPlayer-12.0\nx_main'),
    Path(r'C:\Program Files\Netease\MuMuPlayerGlobal-12.0\nx_main'),
]
ADB=Path(r'C:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe')
MANAGER=ADB.with_name('MuMuManager.exe')
SERIAL=None
INSTANCE_INDEX=None
ANDROID_VERSION=None
TARGET_PACKAGE=None
STATE=ROOT/'runtime-state.json'
CONFIG_PATH=ROOT/'mumu-config.json'

def resolve_adb_from_path(user_path) -> Path | None:
    p=Path(user_path)
    if p.is_file() and p.name.lower()=='adb.exe':return p
    if p.is_file() and p.name.lower()=='mumumanager.exe':
        cand=p.with_name('adb.exe')
        return cand if cand.exists() else None
    if p.is_dir():
        for rel in ('adb.exe','nx_main/adb.exe','shell/adb.exe','vms/adb.exe'):
            cand=p/rel
            if cand.exists():return cand
    return None

def load_custom_adb() -> Path | None:
    if not CONFIG_PATH.exists():return None
    try:
        data=json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
        raw=data.get('adb_path','') if isinstance(data,dict) else ''
        return resolve_adb_from_path(raw) if raw else None
    except (OSError,ValueError):
        return None

def save_custom_adb(user_path) -> Path:
    resolved=resolve_adb_from_path(user_path)
    if not resolved:
        raise ValueError('所选路径中未找到 adb.exe，请选择 MuMu 安装根目录、nx_main/shell 目录或 adb.exe 本身')
    data={}
    if CONFIG_PATH.exists():
        try:
            loaded=json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
            if isinstance(loaded,dict):data=loaded
        except (OSError,ValueError):pass
    data['adb_path']=str(resolved)
    CONFIG_PATH.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    return resolved

def discover_mumu_installs():
    found=[]; seen=set()
    def add_candidate(adb_path):
        if adb_path and adb_path.exists():
            key=str(adb_path.resolve()).lower()
            if key not in seen:
                seen.add(key); found.append((adb_path,adb_path.with_name('MuMuManager.exe')))
    add_candidate(load_custom_adb())
    env_adb=os.environ.get('MUMU_ADB','').strip()
    if env_adb:add_candidate(resolve_adb_from_path(env_adb))
    for folder in MUMU_CANDIDATE_DIRS:
        add_candidate(folder/'adb.exe')
    if not found:
        found.append((ADB,MANAGER))
    return found

def run(args, timeout=10):
    return subprocess.run([str(x) for x in args], capture_output=True, text=True,
                          encoding='utf-8', timeout=timeout,
                          creationflags=subprocess.CREATE_NO_WINDOW)

def detect_target_instance(package_names) -> str:
    global ADB, MANAGER, SERIAL, INSTANCE_INDEX, ANDROID_VERSION, TARGET_PACKAGE
    SERIAL=None; INSTANCE_INDEX=None; ANDROID_VERSION=None; TARGET_PACKAGE=None
    packages=[package_names] if isinstance(package_names,str) else list(package_names)
    installs=discover_mumu_installs()
    ADB,MANAGER=installs[0]
    candidates={}; errors=[]
    for adb_path,mgr_path in installs:
        if not mgr_path.exists():continue
        try:
            result=run([mgr_path,'info','-v','all'])
            data=json.loads(result.stdout) if result.returncode==0 else {}
            rows=data.values() if isinstance(data,dict) else data
            for row in rows:
                if not isinstance(row,dict):continue
                ver_major=str(row.get('android_version','')).split('.')[0]
                if not row.get('is_android_started') or ver_major not in ('12','15'):continue
                port=int(row.get('adb_port',0))
                if 0<port<65536:
                    candidates[f'127.0.0.1:{port}']=(str(row.get('index','?')),ver_major,adb_path,mgr_path)
        except (OSError,ValueError,subprocess.TimeoutExpired) as e:errors.append(str(e))
    if not candidates:errors=[]
    try:
        dev_res=run([ADB,'devices'])
        if dev_res.returncode==0:
            for line in dev_res.stdout.splitlines():
                parts=line.split()
                if len(parts)==2 and parts[1]=='device' and re.fullmatch(r'\d+(?:\.\d+){3}:\d+',parts[0]):
                    if parts[0] not in candidates:
                        candidates[parts[0]]=('?','?',ADB,MANAGER)
        elif not candidates:
            raise RuntimeError('Unable to enumerate ADB devices: '+dev_res.stderr.strip())
    except (OSError,subprocess.TimeoutExpired) as e:
        if not candidates:raise RuntimeError('Unable to enumerate ADB devices: '+str(e)) from None
    matches=[]; seen_boot_ids=set()
    for serial,(index,ver_major,adb_path,mgr_path) in candidates.items():
        try:
            if serial.startswith('127.0.0.1:'):
                conn=run([adb_path,'connect',serial],timeout=4)
                conn_msg=(conn.stdout+' '+conn.stderr).lower()
                if 'unable to connect' in conn_msg or 'cannot connect' in conn_msg or 'refused' in conn_msg:
                    continue
            for pkg in packages:
                result=run([adb_path,'-s',serial,'shell','pidof',pkg],timeout=4)
                if result.returncode==0 and re.fullmatch(r'\d+(?:\s+\d+)*',result.stdout.strip()):
                    boot_res=run([adb_path,'-s',serial,'shell','cat','/proc/sys/kernel/random/boot_id'],timeout=3)
                    boot_id=boot_res.stdout.strip() if boot_res.returncode==0 else ''
                    if boot_id and boot_id in seen_boot_ids:
                        break
                    if boot_id:seen_boot_ids.add(boot_id)
                    if ver_major=='?':
                        v_res=run([adb_path,'-s',serial,'shell','getprop','ro.build.version.release'],timeout=3)
                        if v_res.returncode==0 and v_res.stdout.strip():
                            ver_major=v_res.stdout.strip().split('.')[0]
                    matches.append((serial,index,ver_major,adb_path,mgr_path,pkg))
                elif result.returncode not in (0,1) or result.stderr.strip():
                    err_low=result.stderr.strip().lower()
                    if 'device offline' in err_low or 'not found' in err_low:
                        continue
                    errors.append(serial+': '+result.stderr.strip())
        except (OSError,subprocess.TimeoutExpired) as e:errors.append(serial+': '+str(e))
    if len(matches)>1:raise RuntimeError('Multiple MuMu instances are running the game: '+', '.join(f'{s} ({p})' for s,_,_,_,_,p in matches)+'. Close the game in all but one instance.')
    if errors and matches:raise RuntimeError('Could not rule out another active instance: '+'; '.join(errors))
    if not matches:raise RuntimeError('No running MuMu 12/15 instance has the game open. Start MuMu and open '+', '.join(packages)+'. '+'; '.join(errors))
    SERIAL,INSTANCE_INDEX,ANDROID_VERSION,ADB,MANAGER,TARGET_PACKAGE=matches[0]
    return SERIAL

def adb(*args,timeout=20,check=True):
    if SERIAL is None:raise RuntimeError('No target instance selected')
    try:p=run([ADB,'-s',SERIAL,*args],timeout)
    except subprocess.TimeoutExpired:raise RuntimeError('ADB operation timed out') from None
    if check and p.returncode:raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    return p.stdout

def su_command(command):
    if SERIAL is None:raise RuntimeError('No target instance selected')
    # ADB joins shell arguments: quote the entire su payload for the outer shell.
    return [str(ADB),'-s',SERIAL,'shell','-T','su -c '+shlex.quote(command)]

def privileged(*args,timeout=20,check=True):
    command=shlex.join(str(a) for a in args)
    return su_script(command,timeout=timeout,check=check)

def su_script(command,timeout=20,check=True):
    try:p=run(su_command(command),timeout)
    except subprocess.TimeoutExpired:raise RuntimeError('Magisk su timed out; allow Shell in Magisk superuser settings') from None
    if check and p.returncode:raise RuntimeError('Magisk su command failed: '+(p.stderr.strip() or p.stdout.strip()))
    return p.stdout

def verify_root():
    try:
        if privileged('id','-u',timeout=15).strip()!='0':raise RuntimeError('su did not return UID 0')
    except (OSError,RuntimeError) as e:
        raise RuntimeError('Root (su) unavailable. Enable MuMu Root or grant superuser access to Shell in Magisk, then retry. '+str(e)) from e

def privileged_bytes(*args,input=None,timeout=3):
    p=subprocess.run(su_command(shlex.join(str(a) for a in args)),input=input,
                     capture_output=True,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
    if p.returncode:raise RuntimeError('Privileged binary I/O failed: '+p.stderr.decode('utf-8',errors='replace'))
    return p.stdout

def stage_helper(local,state):
    directory=state['directory'];binary=state['binary'];stage=state['stage']
    adb('push',str(local),stage)
    adb('shell','chmod','644',stage)
    su_script(' && '.join([shlex.join(['mkdir','-m','700',directory]),
                           shlex.join(['cp',stage,binary]),
                           shlex.join(['chmod','700',binary]),
                           shlex.join(['rm','-f','--',stage])]))

def clean_owned(state):
    if state.get('serial') != SERIAL:
        raise RuntimeError('Recovery ledger belongs to a different or unknown instance')
    directory=state.get('directory','')
    if not re.fullmatch(r'/data/local/tmp/czn-session-[0-9a-f]{24}',directory):
        raise RuntimeError('Refusing cleanup of unexpected directory')
    binary=state.get('binary','')
    if not re.fullmatch(re.escape(directory)+r'/cx-[0-9a-f]{12}',binary):
        raise RuntimeError('Refusing cleanup of unexpected binary')
    pid=state.get('pid')
    if pid is None:
        candidates=privileged('pidof',binary.rsplit('/',1)[1],check=False).split()
        if len(candidates)==1 and candidates[0].isdigit():pid=int(candidates[0])
    if pid:
        if not isinstance(pid,int) or pid<2:raise RuntimeError('Invalid runtime PID')
        actual=privileged('readlink',f'/proc/{pid}/exe',check=False).strip()
        if actual==binary:
            # A matching executable in a unique owned directory prevents killing
            # an unrelated process if an old PID has been recycled.
            privileged('kill','-TERM',str(pid))
    port=state.get('port')
    if isinstance(port,int) and 1024<=port<=65535:
        if not re.fullmatch(r'czn-[0-9a-f]{32}',state.get('socket','')):
            raise RuntimeError('Invalid owned socket name')
        forwards=adb('forward','--list')
        expected=f'{SERIAL} tcp:{port} localabstract:{state["socket"]}'
        if expected in forwards:adb('forward','--remove',f'tcp:{port}')
    stage=state.get('stage')
    if stage:
        if not re.fullmatch(r'/data/local/tmp/czn-stage-[0-9a-f]{24}',stage):raise RuntimeError('Invalid staging path')
        privileged('rm','-f','--',stage)
    privileged('rm','-rf','--',directory)
    if su_script(f'if test -e {shlex.quote(directory)}; then echo PRESENT; fi').strip():
        raise RuntimeError('Runtime files could not be removed')

