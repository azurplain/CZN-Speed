import json,unittest
from types import SimpleNamespace
from unittest.mock import patch
import runtime_session as r
class DetectionTests(unittest.TestCase):
 def simulate(self,ports,games,fallback=False):
  def run(args,timeout=10):
   args=list(map(str,args));out='';code=0
   if 'info' in args:
    if fallback:raise OSError('manager unavailable')
    out=json.dumps({str(i):dict(adb_port=p,index=str(i),is_android_started=True,android_version='15.0') for i,p in enumerate(ports)})
   elif 'devices' in args:out='List of devices attached\n'+''.join(f'127.0.0.1:{p}\tdevice\n' for p in ports)
   elif 'pidof' in args:
    out='123\n' if args[2] in games else '';code=0 if out else 1
   return SimpleNamespace(stdout=out,stderr='',returncode=code)
  return patch.object(r,'run',side_effect=run)
 def test_clone(self):
  with self.simulate([16384,16416],['127.0.0.1:16416']):self.assertEqual(r.detect_target_instance('game'),'127.0.0.1:16416')
 def test_ambiguity(self):
  with self.simulate([16384,16416],['127.0.0.1:16384','127.0.0.1:16416']):
   with self.assertRaisesRegex(RuntimeError,'Multiple'):r.detect_target_instance('game')
  self.assertIsNone(r.SERIAL)
 def test_missing(self):
  with self.simulate([16384],[]):
   with self.assertRaisesRegex(RuntimeError,'No running'):r.detect_target_instance('game')
 def test_fallback(self):
  with self.simulate([16416],['127.0.0.1:16416'],True):self.assertEqual(r.detect_target_instance('game'),'127.0.0.1:16416')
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
if __name__=='__main__':unittest.main()

