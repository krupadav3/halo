"""Attribute three pinned compaction routes structurally without scanning or scalar disclosure."""
import argparse
import decimal
import hashlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import re
import sys
import time

DIAGNOSTIC = Path('/tmp/halo-trajectory-protected-leaves-001.py')
DIAGNOSTIC_SHA = '4772285af94c279d312998201c17cc850939f96610ca9ffb72b1b8a2ad4bf0b4'
DESIGN = Path('/tmp/halo-compacted-route-attribution-design.json')
DESIGN_SHA = 'fbd76eadf25af3937f3f647f52c02c41ae8f1547965779e50cfc373d11bde411'
RECEIPT = Path('/tmp/halo-trajectory-protected-leaves-001-run-001/result.json')
RECEIPT_SHA = '7498bf06629b7c53b624885ba505e75c448ecd13b2ca1c3f807f494d00c91b26'
AUDIT = Path('/tmp/halo-protected-leaves001-independent-actual-audit.json')
AUDIT_SHA = 'b306f54f83fe1ea8e244969c82430c5e2a7d0dda6c02e7902819a3493b1414be'
MAX_ROUTE_TOKENS = 512
MAX_HOPS = 128
MAX_ORDINAL = 1000000
MAX_RECORD_BYTES = 32*2**20
COMPACTION_FIELDS = (
    ('message','internal_compaction_summary_protected','private_context'),
    ('replacement_history','compaction_replacement_history_protected','unreviewed_child'),
    ('replacement_history_metadata','compaction_history_metadata_protected','private_context'),
    ('guardian_history','compaction_guardian_metadata_protected','private_context'),
    ('retained_context','compaction_retained_context_protected','private_context'),
    ('mcp_resource_origins','compaction_resource_metadata_protected','unreviewed_child'),
    ('window_number','compaction_window_number_metadata','scalar_domain_uninspected'),
    ('first_window_id','compaction_window_identity_metadata','unreviewed_child'),
    ('previous_window_id','compaction_window_identity_metadata','unreviewed_child'),
    ('window_id','compaction_window_identity_metadata','unreviewed_child'),
    ('compaction_response_id','compaction_response_identity_metadata','optional_string'),
    ('latest_token_usage_record','compaction_usage_metadata_protected','unreviewed_child'),
    ('resume_metadata','compaction_resume_metadata_protected','private_context'),
)


class Rejected(Exception):
    """Fixed metadata error only; never interpolate a native key or value."""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_diagnostic():
    if DIAGNOSTIC.is_symlink() or digest(DIAGNOSTIC)!=DIAGNOSTIC_SHA:
        raise Rejected('structural_dependency_pin')
    module=importlib.util.module_from_spec(importlib.util.spec_from_loader('_halo_structural_dependencies',loader=None))
    module.__file__=str(DIAGNOSTIC)
    exec(compile(DIAGNOSTIC.read_bytes(),str(DIAGNOSTIC),'exec'),module.__dict__)
    return module


def deadline_check(deadline):
    if time.monotonic()>=deadline:raise Rejected('structural_deadline')


def kind(value):
    if value is None:return 'null'
    if type(value) is bool:return 'boolean'
    if type(value) is int or isinstance(value,decimal.Decimal):return 'number'
    if isinstance(value,str):return 'string'
    if isinstance(value,dict):return 'object'
    if isinstance(value,list):return 'array'
    raise Rejected('structural_non_json_type')


def route_steps(route,number):
    if type(number) is not int or number<0:raise Rejected('structural_record_index')
    if not isinstance(route,list) or not 2<=len(route)<=MAX_ROUTE_TOKENS or route[:2]!=['record',number] or type(route[1]) is not int:
        raise Rejected('structural_route_shape')
    steps=[];position=2
    while position<len(route):
        if len(steps)>=MAX_HOPS:raise Rejected('structural_route_hop_bound')
        tag=route[position]
        if tag not in ('dict','list') or position+1>=len(route):raise Rejected('structural_route_shape')
        ordinal=route[position+1]
        if type(ordinal) is not int or not 0<=ordinal<=MAX_ORDINAL:raise Rejected('structural_route_ordinal_bound')
        if tag=='dict':
            if position+2>=len(route) or route[position+2] not in ('key','value'):raise Rejected('structural_route_shape')
            branch=route[position+2];position+=3
            if branch=='key' and position!=len(route):raise Rejected('structural_key_not_terminal')
        else:branch='value';position+=2
        steps.append((tag,ordinal,branch))
    return steps


def resolve(record,number,route,deadline):
    """Follow ordinal containers; scalar type is read, scalar contents are never formatted."""
    steps=route_steps(route,number)
    if not isinstance(record,dict) or record.get('type')!='compacted' or not isinstance(record.get('payload'),dict):
        raise Rejected('structural_native_envelope')
    payload=record['payload'];fields={entry[0] for entry in COMPACTION_FIELDS}
    applicable=len(payload)<=len(fields) and set(payload)<=fields and isinstance(payload.get('message'),str)
    current=record;state='native_record';chain=[];stop=None;stop_hop=None
    for hop,(tag,ordinal,branch) in enumerate(steps):
        deadline_check(deadline)
        key=None
        if tag=='dict':
            if not isinstance(current,dict) or ordinal>=len(current):raise Rejected('structural_dict_ordinal')
            key,value=next(itertools.islice(current.items(),ordinal,ordinal+1))
            if not isinstance(key,str):raise Rejected('structural_non_json_key')
            child=key if branch=='key' else value
        else:
            if not isinstance(current,list) or ordinal>=len(current):raise Rejected('structural_list_ordinal')
            child=current[ordinal]
        deadline_check(deadline)
        if stop is None:
            if branch=='key':stop='dictionary_key_protected'
            elif state=='native_record' and tag=='dict' and key=='payload':
                chain.append({'hop':hop,'schema':'native_rollout','field_id':0,'category':'native_compacted_payload','json_kind':kind(child)})
                if isinstance(child,dict) and applicable:state='compacted_item'
                else:stop='unproven_compaction_shape'
            elif state=='compacted_item' and tag=='dict':
                entry=next(((index,category,mode) for index,(name,category,mode) in enumerate(COMPACTION_FIELDS) if key==name),None)
                if entry is None:stop='unknown_public_field'
                else:
                    field_id,category,mode=entry
                    chain.append({'hop':hop,'schema':'compacted_item','field_id':field_id,'category':category,'json_kind':kind(child)})
                    if mode=='optional_string' and isinstance(child,str):state='plain_string'
                    else:stop=mode if mode!='optional_string' else 'scalar_type_unproven'
            else:stop='unknown_protected'
            if stop is not None:stop_hop=hop
        current=child
    deadline_check(deadline)
    terminal=kind(current)
    return {'leaf_route':list(route),'schema_chain':chain,'terminal_kind':terminal,
        'fully_typed_path':stop is None and state=='plain_string' and terminal=='string',
        'semantic_stop':stop or ('none' if state=='plain_string' else 'unreviewed_terminal'),
        'semantic_stop_hop':stop_hop,'protected':True,
        'scope':'Field ownership/type metadata only; no scalar contents, candidate matching or mapping permission.'}


def targets(receipt,design,roles):
    scan=receipt.get('scan',{})
    if receipt.get('status')!='matched_leaf_diagnostic_complete' or receipt.get('capture_complete') is not True or receipt.get('traversal_complete') is not True or receipt.get('attribution_complete') is not False:
        raise Rejected('structural_receipt_status')
    if scan.get('returncode')!=183 or scan.get('emitted_detections')!=128 or scan.get('errors') or scan.get('signals_sent') or scan.get('stream_bytes',{}).get('stderr')!=0 or receipt.get('errors')!=[]:
        raise Rejected('structural_receipt_capture')
    census=receipt.get('census',{})
    if census.get('outcomes')!={'individually_accepted':118,'blocked_fixed_refusal':10} or len(census.get('rows',[]))!=128:
        raise Rejected('structural_receipt_cohort')
    by_ordinal={row['finding_ordinal']:row for row in census['rows']};collected={}
    for observed in receipt.get('locator',{}).get('rows',[]):
        for hit in observed.get('matches',[]):
            if hit.get('slot')!='unknown_protected':continue
            row=by_ordinal.get(observed.get('finding_ordinal'))
            if not row or row.get('outcome')!='blocked_fixed_refusal' or row.get('carrier',{}).get('record')!='compacted' or hit.get('leaf_kind')!='string_value':raise Rejected('structural_unknown_route_owner')
            name,number=row.get('basename'),row.get('record_index')
            if name not in {role+'.jsonl' for role in roles} or type(number) is not int or number<0:raise Rejected('structural_record_route')
            route=hit.get('leaf_route');route_steps(route,number)
            key=(name,number,tuple(route))
            if key not in collected and len(collected)>=3:raise Rejected('structural_route_count')
            links=collected.setdefault(key,[])
            if sum(len(v) for v in collected.values())>=6:raise Rejected('structural_link_count')
            if type(hit.get('subject_ordinal')) is not int or not 0<=hit['subject_ordinal']<=65:raise Rejected('structural_component_ordinal')
            links.append({'finding_ordinal':observed['finding_ordinal'],'subject_ordinal':hit['subject_ordinal']})
    result=[{'basename':key[0],'record_index':key[1],'leaf_route':list(key[2]),'receipt_match_links':links} for key,links in sorted(collected.items())]
    if len(result)!=3 or sum(len(v) for v in collected.values())!=6 or result!=design.get('fixed_route_inventory'):raise Rejected('structural_exact_route_inventory')
    if len({(r['basename'],r['record_index']) for r in result})!=3:raise Rejected('structural_record_count')
    return result


def verify(diag,base,mapper,gate,helper,scanner,comparator,self_sha):
    for path,expected in ((Path(__file__),self_sha),(DESIGN,DESIGN_SHA),(RECEIPT,RECEIPT_SHA),(AUDIT,AUDIT_SHA)):
        if path.is_symlink() or digest(path)!=expected:raise Rejected('structural_source_pin')
    diag.verify_sources(base,mapper,gate,helper,scanner,comparator,DIAGNOSTIC_SHA)


def read_record(path,offset,helper,deadline):
    deadline_check(deadline)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        stream.seek(offset);raw=stream.readline(MAX_RECORD_BYTES+1)
    if len(raw)>MAX_RECORD_BYTES or not raw.endswith(b'\n'):raise Rejected('structural_record_bound')
    record=helper.parse_record(raw)
    deadline_check(deadline)
    return record


def run(manifest_sha,self_sha,workdir):
    if re.fullmatch('[0-9a-f]{64}',self_sha) is None or Path(__file__).is_symlink() or digest(Path(__file__))!=self_sha:
        raise Rejected('external_structural_source_pin')
    diag=load_diagnostic();base=diag.load(diag.BASE,diag.BASE_SHA,'_halo_structure_census');mapper=base.load_mapper()
    if manifest_sha!=mapper.CURRENT_MANIFEST_SHA256:raise Rejected('structural_manifest_pin')
    os.umask(0o077);mapper.fresh_workdir(workdir)
    started=time.monotonic();deadline=started+60
    helper=mapper.load_pinned(mapper.CODEC,mapper.CODEC_SHA256,'_halo_structure_codec')
    report={'status':'incomplete','errors':[],'rows':[],'scope':'Three existing routes only; no scanner,scalar disclosure,policy exception or export.'}
    try:
        gate=mapper.load_pinned(mapper.GATE,mapper.GATE_SHA256,'_halo_structure_gate')
        scanner=mapper.load_pinned(mapper.SCANNER,mapper.SCANNER_SHA256,'_halo_structure_binary_proof')
        comparator=diag.load(diag.COMPARATOR,diag.COMPARATOR_SHA,'_halo_structure_prior_proof')
        verify(diag,base,mapper,gate,helper,scanner,comparator,self_sha)
        python_sha=digest(Path(sys.executable))
        receipt=json.loads(RECEIPT.read_bytes(),object_pairs_hook=gate.unique_object)
        audit=json.loads(AUDIT.read_bytes(),object_pairs_hook=gate.unique_object)
        design=json.loads(DESIGN.read_bytes(),object_pairs_hook=gate.unique_object)
        if audit.get('status')!='passed_independent_metadata_only_actual_audit' or audit.get('blockers')!=[] or audit.get('runtime_receipt',{}).get('sha256')!=RECEIPT_SHA:raise Rejected('structural_actual_audit_binding')
        selected=targets(receipt,design,gate.ROLES)
        before,counts=gate.verify_export(manifest_sha,mapper.CONTEXT_PREFLIGHT_SHA256)
        if receipt.get('source_manifest_sha256')!=manifest_sha or receipt.get('input_before')!=before or receipt.get('input_after')!=before or mapper.verify_source_scan(gate,manifest_sha,before)!=128:raise Rejected('structural_input_lineage')
        indexes={}
        for name in sorted({row['basename'] for row in selected}):
            deadline_check(deadline)
            indexes[name]=mapper.index_records(mapper.SOURCE/name,before[name]['newline_records'])
            deadline_check(deadline)
        for target in selected:
            deadline_check(deadline)
            name,number=target['basename'],target['record_index']
            if number>=len(indexes[name]):raise Rejected('structural_index_bound')
            record=read_record(mapper.SOURCE/name,indexes[name][number],helper,deadline)
            row=resolve(record,number,target['leaf_route'],deadline)
            if row['terminal_kind']!='string':raise Rejected('structural_record_leaf_kind_changed')
            row.update(basename=name,record_index=number,receipt_match_links=target['receipt_match_links'])
            if len(report['rows'])>=3 or len(helper.encode_json(row).encode('ascii'))>65536:raise Rejected('structural_output_bound')
            report['rows'].append(row)
            del row,record
        after,after_counts=gate.verify_export(manifest_sha,mapper.CONTEXT_PREFLIGHT_SHA256)
        verify(diag,base,mapper,gate,helper,scanner,comparator,self_sha)
        if before!=after or counts!=after_counts or mapper.verify_source_scan(gate,manifest_sha,after)!=128 or digest(Path(sys.executable))!=python_sha:raise Rejected('structural_input_or_tool_changed')
        deadline_check(deadline)
        report.update(status='structural_route_attribution_complete',all_routes_fully_typed=all(row['fully_typed_path'] for row in report['rows']),input_before=before,input_after=after,
            source_manifest_sha256=manifest_sha,source_pins={'resolver':self_sha,'diagnostic':DIAGNOSTIC_SHA,'design':DESIGN_SHA,'runtime_receipt':RECEIPT_SHA,'runtime_audit':AUDIT_SHA},python_executable_sha256=python_sha)
    except Rejected as error:report['errors'].append(str(error))
    except BaseException:report['errors'].append('unexpected_structural_resolver_error')
    report['elapsed_seconds']=time.monotonic()-started
    if len(helper.encode_json(report).encode('ascii'))>2**20:report={'status':'incomplete','errors':['structural_receipt_bound']}
    mapper.write_json(workdir/'result.json',report,helper)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true');parser.add_argument('--manifest-sha256')
    parser.add_argument('--source-sha256');parser.add_argument('--workdir',type=Path)
    args=parser.parse_args()
    if not args.run:parser.print_help();return 0
    if args.manifest_sha256 is None or args.source_sha256 is None or args.workdir is None:parser.error('Explicit manifest, external source SHA and fresh workdir required')
    result=run(args.manifest_sha256,args.source_sha256,args.workdir.absolute());print(json.dumps(result,sort_keys=True))
    return 0 if result['status']=='structural_route_attribution_complete' else 1


if __name__=='__main__':
    try:sys.exit(main())
    except SystemExit:raise
    except BaseException:
        print(json.dumps({'status':'incomplete','error':'structural_start_error'}),file=sys.stderr);sys.exit(1)
