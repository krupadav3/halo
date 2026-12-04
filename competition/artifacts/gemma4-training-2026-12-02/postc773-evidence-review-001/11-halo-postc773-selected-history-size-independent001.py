"""Count changed-file versions across local refs without changing Git state."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path('/Users/suryasure/projects/halo-private')
base = 'db5cca3f2f529557a50dc9c76d116469dfbbdb32'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=root)


def tree(revision):
    entries = {}
    for raw in git('ls-tree', '-rz', revision).split(b'\0'):
        if raw:
            fields, path = raw.split(b'\t', 1)
            mode, kind, oid = fields.decode().split()
            entries[path.decode()] = (mode, kind, oid)
    return entries


assert git('branch', '--show-current').decode().strip() == 'codex/training-optimization'
head = git('rev-parse', 'HEAD').decode().strip()

def working_fingerprint():
    names=set(git('diff','HEAD','--name-only','-z').decode().split('\0'))-{''}
    names.update(set(git('ls-files','--others','--exclude-standard','-z').decode().split('\0'))-{''})
    rows=[]
    for name in sorted(names):
        p=root/name
        assert p.is_file() and not p.is_symlink()
        rows.append((name,len(p.read_bytes()),hashlib.sha256(p.read_bytes()).hexdigest()))
    return hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()

before_working_fingerprint=working_fingerprint()
planned_parent=root/'competition/artifacts/gemma4-training-2026-12-02/protected-leaf-diagnostic-001'
assert not planned_parent.exists()

base_tree = tree(base)
commits = git('rev-list', 'HEAD', '^' + base).decode().splitlines()
versions = set()
for commit in commits:
    for path, entry in tree(commit).items():
        mode, kind, oid = entry
        if kind == 'blob' and base_tree.get(path) != entry:
            versions.add((path, oid))
oids = {oid for path, oid in versions}
response = subprocess.run(['git', 'cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)'],
    cwd=root, input='\n'.join(sorted(oids)) + '\n', text=True, capture_output=True, check=True)
sizes = {}
for line in response.stdout.splitlines():
    oid, kind, size = line.split()
    assert kind == 'blob'
    sizes[oid] = int(size)
dirty = set(git('diff', 'HEAD', '--name-only', '-z').decode().split('\0')) - {''}
dirty.update(set(git('ls-files', '--others', '--exclude-standard', '-z').decode().split('\0')) - {''})
for name in sorted(dirty):
    path = root / name
    assert path.is_file() and not path.is_symlink()
    data = path.read_bytes()
    oid = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
    versions.add((name, oid))
    sizes[oid] = len(data)
total = sum(sizes[oid] for name, oid in versions)
largest = max(sizes.values())
result = {'status': 'passed' if total < 100_000_000 and largest < 10_000_000 else 'limit_exceeded',
    'base': base, 'head': head, 'commits_after_excluding_base_ancestry': len(commits),
    'distinct_path_blob_versions': len(versions), 'distinct_blob_versions': len({oid for name, oid in versions}),
    'conservative_per_path_version_bytes': total, 'unique_blob_bytes': sum(sizes[oid] for oid in {o for n, o in versions}),
    'maximum_changed_blob_bytes': largest, 'working_paths': len(dirty),
    'working_bytes': sum((root / name).stat().st_size for name in dirty),
    'limit_bytes': 100_000_000, 'remaining_conservative_bytes': 100_000_000 - total,
    'method': 'Selected integration HEAD history, distinct(path,blob) versions differing from approved official base, plus working versions; deleted historical files included. Public base ancestry excluded. Shared blobs counted again per path. Unmerged private experimental branches are not included; their aggregate is retained in the separate all-ref report.',
    'scope': 'Changed-file contents per competition AGENTS rule, not a whole-repository disk/object size or final public-fork certification.'}
assert git('rev-parse','HEAD').decode().strip()==head
assert working_fingerprint()==before_working_fingerprint
result.update({'working_content_fingerprint':before_working_fingerprint,
    'state_stable_during_calculation':True,
    'planned_archive_bytes':402720,
    'projected_conservative_bytes_with_archive':total+402720,
    'projected_remaining_bytes_with_archive':100_000_000-total-402720,
    'projected_with_archive_status':'passed' if total+402720<100_000_000 else 'limit_exceeded',
    'all_ref_history_included':False,
    'all_ref_limit_claim':False,
    'source_method_sha256':'5a942ca7e4d7096de4c18f492e0682f47ab0dbb84fdab5ce225a7e003c9c8991'})
output = Path('/tmp/halo-postc773-selected-history-size-independent001.json')
assert not output.exists()
output.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
