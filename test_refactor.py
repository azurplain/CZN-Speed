import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import controller_native as cn
import runtime_session as r
class DetectionTests(unittest.TestCase):
 def simulate(self,ports,games,fallback=False,android_version='15.0'):
  def run(args,timeout=10):
   args=list(map(str,args));out='';code=0
   if 'info' in args:
    if fallback:raise OSError('manager unavailable')
    out=json.dumps({str(i):dict(adb_port=p,index=str(i),is_android_started=True,android_version=android_version) for i,p in enumerate(ports)})
   elif 'devices' in args:out='List of devices attached\n'+''.join(f'127.0.0.1:{p}\tdevice\n' for p in ports)
   elif 'pidof' in args:
    serial=args[2]; pkg=args[-1]
    hit=(serial in games) if isinstance(games,list) else (games.get(serial)==pkg)
    out='123\n' if hit else '';code=0 if out else 1
   return SimpleNamespace(stdout=out,stderr='',returncode=code)
  fake_install=[(Path('adb.exe'),Path('MuMuManager.exe'))]
  return patch.multiple(r,run=patch.DEFAULT,discover_mumu_installs=lambda:fake_install) if False else (
   patch.object(r,'run',side_effect=run),
   patch.object(r,'discover_mumu_installs',return_value=fake_install),
   patch.object(Path,'exists',return_value=True),
  )
 def _run_sim(self,ports,games,fallback=False,android_version='15.0'):
  import contextlib
  stack=contextlib.ExitStack()
  for cm in self.simulate(ports,games,fallback,android_version):stack.enter_context(cm)
  return stack
 def test_clone(self):
  with self._run_sim([16384,16416],['127.0.0.1:16416']):self.assertEqual(r.detect_target_instance('game'),'127.0.0.1:16416')
 def test_android12_cn_package(self):
  with self._run_sim([16416],{'127.0.0.1:16416':'com.tencent.czn'},android_version='12.0'):
   self.assertEqual(r.detect_target_instance(['com.smilegate.chaoszero.stove.google','com.tencent.czn']),'127.0.0.1:16416')
   self.assertEqual(r.ANDROID_VERSION,'12')
   self.assertEqual(r.TARGET_PACKAGE,'com.tencent.czn')
 def test_ambiguity(self):
  with self._run_sim([16384,16416],['127.0.0.1:16384','127.0.0.1:16416']):
   with self.assertRaisesRegex(RuntimeError,'Multiple'):r.detect_target_instance('game')
  self.assertIsNone(r.SERIAL)
 def test_missing(self):
  with self._run_sim([16384],[]):
   with self.assertRaisesRegex(RuntimeError,'No running'):r.detect_target_instance('game')
 def test_fallback(self):
  with self._run_sim([16416],['127.0.0.1:16416'],True):self.assertEqual(r.detect_target_instance('game'),'127.0.0.1:16416')
 def test_bridge_mode_lan_ip_and_boot_id_dedup(self):
  def run(args,timeout=10):
   args=list(map(str,args));out='';err='';code=0
   if 'info' in args:
    out=json.dumps({'1':dict(adb_port=16416,index='1',is_android_started=True,android_version='12.0')})
   elif 'devices' in args:
    out='List of devices attached\n10.183.138.196:5555\tdevice\n'
   elif 'connect' in args and '127.0.0.1:16416' in args:
    out='cannot connect to 127.0.0.1:16416: connection refused'
   elif 'pidof' in args and '10.183.138.196:5555' in args and args[-1]=='com.tencent.czn':
    out='4650\n'
   elif 'boot_id' in ' '.join(args):
    out='boot-uuid-1\n'
   elif 'ro.build.version.release' in args:
    out='12\n'
   else:
    code=1
   return SimpleNamespace(stdout=out,stderr=err,returncode=code)
  fake_install=[(Path('adb.exe'),Path('MuMuManager.exe'))]
  with patch.object(r,'run',side_effect=run),patch.object(r,'discover_mumu_installs',return_value=fake_install),patch.object(Path,'exists',return_value=True):
   self.assertEqual(r.detect_target_instance(['com.smilegate.chaoszero.stove.google','com.tencent.czn']),'10.183.138.196:5555')
   self.assertEqual(r.ANDROID_VERSION,'12')
   self.assertEqual(r.TARGET_PACKAGE,'com.tencent.czn')
 def test_wrong_cleanup(self):
  r.SERIAL='127.0.0.1:16416'
  with self.assertRaisesRegex(RuntimeError,'different'):r.clean_owned({'serial':'127.0.0.1:16384'})
class SuTests(unittest.TestCase):
 def setUp(self):r.SERIAL='127.0.0.1:16416'
 def test_granted(self):
  with patch.object(r,'run',return_value=SimpleNamespace(stdout='0\n',stderr='',returncode=0)) as mock:
   r.verify_root();self.assertIn("su -c 'id -u'",mock.call_args.args[0])
 def test_denied(self):
  with patch.object(r,'run',return_value=SimpleNamespace(stdout='',stderr='Permission denied',returncode=1)):
   with self.assertRaisesRegex(RuntimeError,'grant superuser'):r.verify_root()
 def test_not_root(self):
  with patch.object(r,'run',return_value=SimpleNamespace(stdout='2000\n',stderr='',returncode=0)):
   with self.assertRaisesRegex(RuntimeError,'UID 0'):r.verify_root()
 def test_quotes(self):
  import shlex
  command=shlex.join(['cat',"/path with spaces/it's"])
  outer=shlex.split(r.su_command(command)[-1]);self.assertEqual(outer,['su','-c',command])
 def test_stage(self):
  state=dict(directory='/data/local/tmp/czn-session-'+'a'*24,binary='/data/local/tmp/czn-session-'+'a'*24+'/cx-'+'b'*12,stage='/data/local/tmp/czn-stage-'+'c'*24)
  with patch.object(r,'adb') as adb,patch.object(r,'su_script') as su:
   r.stage_helper('local',state)
   self.assertEqual(adb.call_args_list[0].args,('push','local',state['stage']))
   command=su.call_args.args[0]
   for part in ('mkdir -m 700','cp ','chmod 700','rm -f --'):self.assertIn(part,command)
 def test_cleanup(self):
  state=dict(serial=r.SERIAL,directory='/data/local/tmp/czn-session-'+'a'*24,binary='/data/local/tmp/czn-session-'+'a'*24+'/cx-'+'b'*12,stage='/data/local/tmp/czn-stage-'+'c'*24,pid=123)
  with patch.object(r,'privileged',return_value=state['binary']) as su,patch.object(r,'su_script',return_value=''):
   r.clean_owned(state)
   self.assertIn(unittest.mock.call('kill','-TERM','123'),su.call_args_list)
   self.assertIn(unittest.mock.call('rm','-rf','--',state['directory']),su.call_args_list)
 def test_binary_io(self):
  with patch.object(r.subprocess,'run',return_value=SimpleNamespace(stdout=b'\x00\xff',stderr=b'',returncode=0)) as mock:
   self.assertEqual(r.privileged_bytes('cat',input=b'\x00\xff'),b'\x00\xff')
   self.assertEqual(mock.call_args.kwargs['input'],b'\x00\xff')
   self.assertIn('su -c cat',mock.call_args.args[0])
class NativeControllerProbeTests(unittest.TestCase):
 STAT_40744='40744 (ro.stove.google) S 37482 37482 1 0 -1 4194624 1 1 1 1 1 1 1 1 10 -10 96 0 369303 0 0'
 STAT_41046='41046 (ro.stove.google) S 40744 37482 1 0 -1 4194624 1 1 1 1 1 1 1 1 10 -10 96 0 369400 0 0'
 def _bare_controller(self,log_path):
  c=object.__new__(cn.Controller)
  c.serial='127.0.0.1:16384';c.pid=40744;c.start_time='369303'
  c.last_query=None;c._fault_recorded=False;c.log=log_path.open('a',encoding='utf-8')
  return c
 def test_parse_proc_stat(self):
  self.assertEqual(cn.parse_proc_stat(self.STAT_40744),(37482,'369303'))
  self.assertEqual(cn.parse_proc_stat('10 (weird ) name) S 9 1 1 0 -1 0 0 0 0 0 0 0 0 0 0 0 1 0 777 0'),(9,'777'))
  self.assertIsNone(cn.parse_proc_stat('malformed'))
 def test_parse_proc_probe(self):
  self.assertEqual(cn.parse_proc_probe('0\n===\n'+self.STAT_40744,'369303'),('foreground',True))
  self.assertEqual(cn.parse_proc_probe('700\n===\n'+self.STAT_40744,'369303'),('background',False))
  self.assertEqual(cn.parse_proc_probe('GONE\n','369303'),('gone',None))
  self.assertEqual(cn.parse_proc_probe('0\n===\n'+self.STAT_41046,'369303'),('restarted',None))
  self.assertEqual(cn.parse_proc_probe('bad\n===\n'+self.STAT_40744,'369303'),('ambiguous',False))
  self.assertEqual(cn.parse_proc_probe('','369303'),('ambiguous',False))
 def test_resolve_game_process_filters_child(self):
  maps='7584000000-7584001000 r--p 00000000 fd:00 1 /data/app/x/lib/arm64/libssr.so\n'
  def fake_priv(*args,check=True):
   if args==('cat','/proc/40744/stat'):return self.STAT_40744
   if args==('cat','/proc/41046/stat'):return self.STAT_41046
   if args[0]=='cat' and args[1].endswith('/maps'):return maps
   return ''
  with patch.object(cn,'adb',return_value='40744 41046\n') as mock_adb,patch.object(cn,'privileged',side_effect=fake_priv):
   c=object.__new__(cn.Controller)
   pid,start_time,_,line=c.resolve_game_process()
  self.assertEqual((pid,start_time),(40744,'369303'))
  self.assertIn('/libssr.so',line)
  mock_adb.assert_called_once_with('shell','pidof',cn.PACKAGE,timeout=4,check=False)
 def test_heartbeat_ambiguous_pauses_and_faults_logged(self):
  with tempfile.TemporaryDirectory() as tmp:
   lp=Path(tmp)/'log.jsonl';bp=Path(tmp)/'log.prev.jsonl'
   with patch.object(cn,'LOG_PATH',lp),patch.object(cn,'LOG_BACKUP_PATH',bp):
    c=self._bare_controller(lp)
    try:
     with patch.object(cn,'adb',return_value='unexpected'),patch.object(c,'request',return_value={'foreground':False}) as req:
      c.heartbeat()
      req.assert_called_once_with('H 0')
     self.assertEqual(c.last_query['status'],'ambiguous')
     with patch.object(cn,'adb',return_value='GONE'):
      with self.assertRaisesRegex(RuntimeError,'exited or restarted'):c.heartbeat()
     events=[json.loads(line) for line in lp.read_text(encoding='utf-8').splitlines()]
     self.assertEqual(events[-1]['event'],'fault')
     self.assertEqual(events[-1]['data']['reason'],'game_process_gone')
     self.assertEqual(events[-1]['data']['last_query']['status'],'gone')
    finally:
     c.log.close()
 def test_heartbeat_adb_error_records_fault(self):
  with tempfile.TemporaryDirectory() as tmp:
   lp=Path(tmp)/'log.jsonl';bp=Path(tmp)/'log.prev.jsonl'
   with patch.object(cn,'LOG_PATH',lp),patch.object(cn,'LOG_BACKUP_PATH',bp):
    c=self._bare_controller(lp)
    try:
     with patch.object(cn,'adb',side_effect=RuntimeError('ADB operation timed out')):
      with self.assertRaisesRegex(RuntimeError,'timed out'):c.heartbeat()
     events=[json.loads(line) for line in lp.read_text(encoding='utf-8').splitlines()]
     self.assertEqual(events[-1]['event'],'fault')
     self.assertEqual(events[-1]['data']['reason'],'probe_error')
     self.assertEqual(events[-1]['data']['last_query']['status'],'error')
    finally:
     c.log.close()
 def test_log_rotation(self):
  with tempfile.TemporaryDirectory() as tmp:
   lp=Path(tmp)/'log.jsonl';bp=Path(tmp)/'log.prev.jsonl'
   with patch.object(cn,'LOG_PATH',lp),patch.object(cn,'LOG_BACKUP_PATH',bp),patch.object(cn,'LOG_MAX_BYTES',80):
    c=object.__new__(cn.Controller);c.log=None;c._open_log()
    try:
     c.record('a',{'msg':'x'*100})
     c.record('b',{'msg':'y'})
    finally:
     c.log.close()
   self.assertTrue(bp.exists())
   self.assertTrue(lp.exists())
   self.assertIn('"event": "a"',bp.read_text(encoding='utf-8'))
   self.assertIn('"event": "b"',lp.read_text(encoding='utf-8'))
 def test_validate_factor_range(self):
  for ok in (1,1.0,1.5,2,5,7.5,10,'10.0'):
   self.assertEqual(cn.validate_factor(ok),float(ok))
  for bad in (0,0.5,-1,10.5,float('nan'),float('inf'),'bad',None):
   with self.assertRaises(ValueError):cn.validate_factor(bad)
 def test_helper_checksum_matches(self):
  import hashlib
  local=cn.ROOT/'tools/native-clock'
  expected=(cn.ROOT/'tools/native-clock.sha256').read_text(encoding='ascii').strip()
  self.assertEqual(hashlib.sha256(local.read_bytes()).hexdigest(),expected)
 def test_replace_with_retry_recovers_winerror32(self):
  with tempfile.TemporaryDirectory() as tmp:
   src=Path(tmp)/'a.tmp';dst=Path(tmp)/'a.json';src.write_text('ok',encoding='utf-8')
   orig_replace=Path.replace;calls={'n':0}
   def flaky(self_path,target):
    calls['n']+=1
    if calls['n']<3:raise PermissionError(13,'locked')
    return orig_replace(self_path,target)
   with patch.object(Path,'replace',flaky):
    cn.replace_with_retry(src,dst,retries=5,delay=0)
   self.assertEqual(calls['n'],3)
   self.assertEqual(dst.read_text(encoding='utf-8'),'ok')
 def test_probe_foreground_reconnects_once_on_adb_restart(self):
  with tempfile.TemporaryDirectory() as tmp:
   lp=Path(tmp)/'log.jsonl';bp=Path(tmp)/'log.prev.jsonl'
   with patch.object(cn,'LOG_PATH',lp),patch.object(cn,'LOG_BACKUP_PATH',bp):
    c=self._bare_controller(lp)
    try:
     err=RuntimeError("* daemon not running\nadb.exe: device '127.0.0.1:16384' not found")
     with patch.object(cn,'adb',side_effect=[err,'0\n===\n'+self.STAT_40744]),patch.object(cn.transport,'run') as mock_run:
      self.assertTrue(c.probe_foreground())
      mock_run.assert_called_once_with([cn.transport.ADB,'connect','127.0.0.1:16384'],timeout=4)
     events=[json.loads(line)['event'] for line in lp.read_text(encoding='utf-8').splitlines()]
     self.assertIn('adb_reconnected',events)
    finally:
     c.log.close()
 def test_custom_mumu_path_resolve_and_save(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'nx_main').mkdir();adb_file=root/'nx_main'/'adb.exe';adb_file.write_bytes(b'MZ')
   cfg=root/'mumu-config.json'
   with patch.object(r,'CONFIG_PATH',cfg):
    saved=r.save_custom_adb(root)
    self.assertEqual(saved,adb_file)
    self.assertEqual(r.load_custom_adb(),adb_file)
    with self.assertRaises(ValueError):r.save_custom_adb(root/'missing')
 def test_dynamic_engine_layout_fallback_and_alert(self):
  import engine_layout
  with tempfile.TemporaryDirectory() as tmp:
   cache_path=Path(tmp)/'cache.json'
   fake_layout={'director_off':0x3c05128,'sig_off':0x2103f40,'sig':'005402bdc0035fd6','sched_off':0xd8,'scene_off':0x1c8,'scale_off':0x254,'ts_off':0x38,'tag_off':0xe8,'children_off':0x198,'name_off':0x1d8}
   c=object.__new__(cn.Controller)
   c.package='com.tencent.czn';c.profile=cn.PROFILES['com.tencent.czn'];c.region_label='国服';c.game_version='1.0.999'
   with patch.object(cn,'LAYOUT_CACHE_PATH',cache_path),patch.object(cn,'adb'),patch.object(engine_layout,'resolve_libssr_layout',return_value=fake_layout):
    spec=c.resolve_engine_spec('/data/app/libssr.so','new_hash_123')
    self.assertTrue(spec.startswith('auto:com.tencent.czn:2103f40:005402bdc0035fd6:3c05128:'))
    self.assertEqual(c.layout_mode,'auto')
    spec2=c.resolve_engine_spec('/data/app/libssr.so','new_hash_123')
    self.assertEqual(spec2,spec)
    self.assertEqual(c.layout_mode,'cached')
   with patch.object(cn,'LAYOUT_CACHE_PATH',cache_path),patch.object(cn,'adb'),patch.object(engine_layout,'resolve_libssr_layout',side_effect=RuntimeError('缺少关键引擎符号')):
    with self.assertRaisesRegex(RuntimeError,'引擎偏移已变化'):c.resolve_engine_spec('/data/app/libssr.so','broken_hash_456')
 def test_set_guard_sends_command(self):
  with tempfile.TemporaryDirectory() as tmp:
   lp=Path(tmp)/'log.jsonl';bp=Path(tmp)/'log.prev.jsonl'
   with patch.object(cn,'LOG_PATH',lp),patch.object(cn,'LOG_BACKUP_PATH',bp):
    c=self._bare_controller(lp)
    try:
     with patch.object(c,'request',return_value={'guardEnabled':False}) as req:
      c.set_guard(False);req.assert_called_with('G 0')
     with patch.object(c,'request',return_value={'guardEnabled':True}) as req:
      c.set_guard(True);req.assert_called_with('G 1')
    finally:
     c.log.close()
 def test_i18n_all_languages_complete(self):
  import i18n
  base_keys=set(i18n.STRINGS['zh_CN'].keys())
  for code in ('zh_CN','zh_TW','en','ja','ko'):
   self.assertEqual(set(i18n.STRINGS[code].keys()),base_keys,f'Missing keys in {code}')
  with tempfile.TemporaryDirectory() as tmp:
   cfg=Path(tmp)/'mumu-config.json'
   with patch.object(i18n,'CONFIG_PATH',cfg):
    i18n.save_language('ko')
    self.assertEqual(i18n.load_language(),'ko')
 def test_controller_deferred_connect_and_detach(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   with patch.object(cn,'ROOT',root),patch.object(cn,'LOG_PATH',root/'evidence/log.jsonl'),patch.object(cn,'LOG_BACKUP_PATH',root/'evidence/log.prev.jsonl'),patch.object(cn,'NATIVE_STATE',root/'state.json'):
    c=cn.Controller(auto_connect=False)
    try:
     self.assertFalse(c.connected)
     self.assertIsNotNone(c.lock)
     c.detach()
     self.assertFalse(c.connected)
     self.assertIsNotNone(c.lock)
     self.assertFalse(c.log.closed)
    finally:
     c.close()
if __name__=='__main__':unittest.main()

