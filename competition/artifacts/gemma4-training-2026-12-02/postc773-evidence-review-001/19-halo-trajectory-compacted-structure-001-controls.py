"""Authored fabricated structural controls; no project records, scanner or provider inputs."""
import copy
import decimal
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
from unittest import mock

sys.dont_write_bytecode=True
SOURCE=Path('/tmp/halo-trajectory-compacted-structure-001.py')
spec=importlib.util.spec_from_file_location('_halo_structural_controls',SOURCE)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
checks=[]
PRIVATE='fabricated_private_scalar_648217'
KEY='fabricated_private_key_648217'


def equal(a,b):assert a==b,(a,b)
def check(name,fn):fn();checks.append(name)
def refused(fn,code):
 try:fn()
 except m.Rejected as error:equal(str(error),code)
 else:raise AssertionError('expected fixed refusal missing')


def record(payload):return {'type':'compacted','payload':payload}
def route(number=0,field=1):return ['record',number,'dict',1,'value','dict',field,'value']
def resolve(value,path=None):return m.resolve(value,0,path or route(),time.monotonic()+30)


def known_leaf():
 r=record({'message':'private summary','compaction_response_id':PRIVATE})
 got=resolve(r)
 equal([x['category'] for x in got['schema_chain']],['native_compacted_payload','compaction_response_identity_metadata'])
 assert got['fully_typed_path'] and got['protected'] and got['terminal_kind']=='string'
 assert PRIVATE not in json.dumps(got)
check('public_plain_string_identity_field_is_typed_but_always_protected',known_leaf)


class QuietString(str):
 def __str__(self):raise AssertionError('terminal scalar stringified')
 def __repr__(self):raise AssertionError('terminal scalar repr')
 def __eq__(self,other):raise AssertionError('terminal scalar compared')
 def __hash__(self):raise AssertionError('terminal scalar hashed')


def no_scalar_inspection():
 r=record({'message':QuietString('summary'),'compaction_response_id':QuietString(PRIVATE)})
 got=resolve(r)
 assert got['fully_typed_path'] and got['terminal_kind']=='string'
 json.dumps(got)
check('terminal_and_summary_scalar_sentinels_never_render_compare_hash',no_scalar_inspection)

for field,expected in [('message','private_context'),('replacement_history','unreviewed_child'),
 ('replacement_history_metadata','private_context'),('guardian_history','private_context'),
 ('retained_context','private_context'),('mcp_resource_origins','unreviewed_child'),
 ('resume_metadata','private_context'),('latest_token_usage_record','unreviewed_child')]:
 def stopped(field=field,expected=expected):
  if field=='message':
   r=record({'message':PRIVATE});path=route(field=0)
  else:
   r=record({'message':'summary',field:{KEY:[{'value':PRIVATE}]}})
   path=route()+['dict',0,'value','list',0,'dict',0,'value']
  got=resolve(r,path)
  equal(got['semantic_stop'],expected)
  assert not got['fully_typed_path'] and got['protected']
  rendered=json.dumps(got)
  assert PRIVATE not in rendered and KEY not in rendered and 'value' not in [x['category'] for x in got['schema_chain']]
 check('stop_'+field+'_without_promoting_its_tail',stopped)


def unknown_and_lookalikes():
 r=record({'message':'summary',KEY:{'payload':{'compaction_response_id':PRIVATE}}})
 got=resolve(r,route()+['dict',0,'value','dict',0,'value'])
 assert not got['fully_typed_path'] and got['semantic_stop']=='unproven_compaction_shape'
 equal(len(got['schema_chain']),1)
 r=record({'message':'summary','retained_context':{'payload':{'compaction_response_id':PRIVATE}}})
 got=resolve(r,route()+['dict',0,'value','dict',0,'value'])
 equal(len(got['schema_chain']),2);assert not got['fully_typed_path']
 for value in ({'type':'event_msg','payload':r},{'type':'response_item','payload':r},[],'not-json-record'):
  refused(lambda value=value:resolve(value),'structural_native_envelope')
check('unknown_root_or_deep_public_lookalike_never_restarts_semantics',unknown_and_lookalikes)


def key_numeric_null_and_type():
 r=record({'message':'summary','compaction_response_id':PRIVATE})
 got=resolve(r,route()[:-1]+['key'])
 equal(got['semantic_stop'],'dictionary_key_protected');assert not got['fully_typed_path']
 for value,expected in [(None,'null'),(True,'boolean'),(123456789012345678901,'number'),(decimal.Decimal('1.2000'),'number'),([], 'array'),({},'object')]:
  got=resolve(record({'message':'summary','compaction_response_id':value}))
  equal(got['terminal_kind'],expected);assert got['protected'] and not got['fully_typed_path']
  if value==123456789012345678901:assert '123456789012345678901' not in json.dumps(got)
check('key_and_numeric_null_wrong_type_are_metadata_only_protected',key_numeric_null_and_type)

for path,code in [(['record',1,'dict',1,'value'],'structural_route_shape'),
 (['record',0,'dict',True,'value'],'structural_route_ordinal_bound'),
 (['record',0,'dict',-1,'value'],'structural_route_ordinal_bound'),
 (['record',0,'dict',m.MAX_ORDINAL+1,'value'],'structural_route_ordinal_bound'),
 (['record',0,'dict',1,'other'],'structural_route_shape'),
 (['record',0,'dict',1,'key','dict',0,'value'],'structural_key_not_terminal')]:
 check('invalid_route_'+str(len(checks)),lambda path=path,code=code:refused(lambda:m.route_steps(path,0),code))


def actual_container_bounds():
 r=record({'message':'summary','retained_context':[PRIVATE]})
 refused(lambda:resolve(r,route()+['dict',0,'value']),'structural_dict_ordinal')
 refused(lambda:resolve(r,route()+['list',1]),'structural_list_ordinal')
 refused(lambda:resolve(r,['record',0,'dict',9,'value']),'structural_dict_ordinal')
 refused(lambda:m.route_steps(route(),True),'structural_record_index')
 with mock.patch.object(m,'MAX_ROUTE_TOKENS',3):refused(lambda:m.route_steps(route(),0),'structural_route_shape')
 with mock.patch.object(m,'MAX_HOPS',1):refused(lambda:m.route_steps(route(),0),'structural_route_hop_bound')
 with mock.patch.object(m.time,'monotonic',return_value=2):refused(lambda:m.resolve(r,0,route(),1),'structural_deadline')
check('container_ordinal_route_hop_and_deadline_caps',actual_container_bounds)


def synthetic_receipt():
 rows=[{'finding_ordinal':i+1,'outcome':'individually_accepted' if i<118 else 'blocked_fixed_refusal','carrier':{'record':'other'},'basename':'root.jsonl','record_index':i} for i in range(128)]
 locator=[];inventory=[]
 for n in range(10):
  ordinal=119+n;hits=[]
  if n<3:
   rows[ordinal-1].update(carrier={'record':'compacted'},record_index=n)
   for subject in (0,1):hits.append({'slot':'unknown_protected','leaf_kind':'string_value','leaf_route':route(n),'subject_ordinal':subject})
   inventory.append({'basename':'root.jsonl','record_index':n,'leaf_route':route(n),'receipt_match_links':[{'finding_ordinal':ordinal,'subject_ordinal':i} for i in (0,1)]})
  locator.append({'finding_ordinal':ordinal,'matches':hits})
 receipt={'status':'matched_leaf_diagnostic_complete','capture_complete':True,'traversal_complete':True,'attribution_complete':False,
  'scan':{'returncode':183,'emitted_detections':128,'errors':[],'signals_sent':[],'stream_bytes':{'stderr':0}},'errors':[],
  'census':{'outcomes':{'individually_accepted':118,'blocked_fixed_refusal':10},'rows':rows},'locator':{'rows':locator}}
 return receipt,{'fixed_route_inventory':inventory}


def exact_inventory():
 receipt,design=synthetic_receipt();before=copy.deepcopy(receipt)
 equal(m.targets(receipt,design,('root',)),design['fixed_route_inventory'])
 equal(receipt,before)
 for name,mutate,code in [
  ('bad_capture',lambda r:r.update(capture_complete=False),'structural_receipt_status'),
  ('scan_errors',lambda r:r['scan'].update(errors=['fixed']),'structural_receipt_capture'),
  ('wrong_count',lambda r:r['scan'].update(emitted_detections=127),'structural_receipt_capture'),
  ('wrong_owner',lambda r:r['census']['rows'][118].update(carrier={'record':'other'}),'structural_unknown_route_owner'),
  ('arbitrary_file',lambda r:r['census']['rows'][118].update(basename='../../private'),'structural_record_route'),
  ('boolean_record',lambda r:r['census']['rows'][118].update(record_index=True),'structural_record_route'),
  ('boolean_part',lambda r:r['locator']['rows'][0]['matches'][0].update(subject_ordinal=True),'structural_component_ordinal'),
  ('key_kind',lambda r:r['locator']['rows'][0]['matches'][0].update(leaf_kind='key'),'structural_unknown_route_owner'),
  ('missing_link',lambda r:r['locator']['rows'][0]['matches'].pop(),'structural_exact_route_inventory')]:
  r=copy.deepcopy(receipt);mutate(r);refused(lambda r=r:m.targets(r,design,('root',)),code)
 bad=copy.deepcopy(design);bad['fixed_route_inventory'][0]['record_index']=99
 refused(lambda:m.targets(receipt,bad,('root',)),'structural_exact_route_inventory')
check('three_exact_routes_six_links_and_rejected_metadata_drift',exact_inventory)


def bounded_record_read():
 class Codec:
  @staticmethod
  def parse_record(raw):return json.loads(raw)
 with tempfile.TemporaryDirectory(prefix='halo-structure-fabricated-') as directory:
  p=Path(directory)/'synthetic.jsonl';first=b'{"a":1}\n';second=b'{"b":"fabricated"}\n';p.write_bytes(first+second)
  equal(m.read_record(p,len(first),Codec,time.monotonic()+30),{'b':'fabricated'})
  with mock.patch.object(m,'MAX_RECORD_BYTES',3):refused(lambda:m.read_record(p,0,Codec,time.monotonic()+30),'structural_record_bound')
  p.write_bytes(b'{"a":1}')
  refused(lambda:m.read_record(p,0,Codec,time.monotonic()+30),'structural_record_bound')
  link=Path(directory)/'alias.jsonl';link.symlink_to(p)
  try:m.read_record(link,0,Codec,time.monotonic()+30)
  except OSError:pass
  else:raise AssertionError('symlink target opened')
check('bounded_fabricated_record_offset_framing_and_NOFOLLOW',bounded_record_read)


def metadata_pin_and_inert():
 refused(lambda:m.verify(None,None,None,None,None,None,None,'0'*64),'structural_source_pin')
 for argv in ([],['--help']):
  result=subprocess.run([sys.executable,str(SOURCE),*argv],capture_output=True,text=True,timeout=5)
  equal(result.returncode,0);equal(result.stderr,'');assert '--run' in result.stdout
 result=subprocess.run([sys.executable,str(SOURCE),'--run','--manifest-sha256','0'*64,'--source-sha256','0'*64,'--workdir','/tmp/structure-control-must-not-exist-648217'],capture_output=True,text=True,timeout=5)
 equal(result.returncode,1);equal(json.loads(result.stderr),{'status':'incomplete','error':'structural_start_error'})
 assert 'Traceback' not in result.stderr and not Path('/tmp/structure-control-must-not-exist-648217').exists()
check('source_drift_inert_help_and_fixed_error_before_private_read',metadata_pin_and_inert)

print(json.dumps({'status':'synthetic_controls_passed','count':len(checks),'checks':checks,
 'private_inputs_read':False,'scanner_Git_provider_network_executed':False,
 'sources_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE,Path(__file__))}},indent=2))
