"""CWRP-02 · Python 3.9+ on POSIX. Run from the project root.
  python3 -B cwrp.py health
  python3 -B cwrp.py guard --peak-mib 2048 --peak-files 1000 --target . && make
  python3 -B cwrp.py manifest REVISION AGENTS.md cwrp.py > /tmp/checkpoint.json
  python3 -B cwrp.py verify < /tmp/checkpoint.json
  python3 -B cwrp.py selftest

Pass peak ADDITIONAL demand including concurrent work and margin. Repeat
--target for other output directories. Conservatively apply the full estimate
to each volume including cwd and temp. This preflight reserves no capacity.
Explicit project-relative files only. Keep the manifest outside the selection.
Compare a separate restored copy against a trusted manifest. Matching bytes
do not establish backup completeness or buildability. No uploads or cleanup.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

LEVELS = ('healthy', 'inspect', 'reclaim', 'suspend', 'recovery-only')


def level(percent):
    return sum(percent >= limit for limit in (60, 75, 85, 90))


def metric(total, free, available, demand):
    if not 0 <= available <= free <= total or total == 0:
        raise ValueError('unknown filesystem capacity')
    used = total - free
    capacity = used + available
    if not capacity:
        raise ValueError('no usable capacity')
    def percent(amount):
        return (100 * amount + capacity - 1) // capacity
    return dict(available=available, current=percent(used),
                projected=percent(used + demand), fits=demand <= available)


def decision(metrics):
    peak = max(m['projected'] for m in metrics)
    return dict(action=LEVELS[level(peak)],
                blocked=peak >= 75 or not all(m['fits'] for m in metrics))


def inspect(targets, mib, files):
    results = {}
    for path in dict.fromkeys(['.', os.getenv('TMPDIR') or '/tmp', *targets]):
        if not Path(path).is_dir():
            raise ValueError('expected existing directory: ' + path)
        s = os.statvfs(path)
        unit = s.f_frsize or s.f_bsize
        space = metric(s.f_blocks * unit, s.f_bfree * unit,
                       s.f_bavail * unit, mib * 1048576)
        nodes = metric(s.f_files, s.f_ffree, s.f_favail, files)
        results[path] = dict(bytes=space, inodes=nodes, **decision([space, nodes]))
    return results


def record(name):
    path = Path(name)
    if (not name or path.is_absolute() or '..' in path.parts or
            str(path) != name or '.git' in path.parts or
            any(p.is_symlink() for p in [path, *path.parents]) or not path.is_file()):
        raise ValueError('require regular project file: ' + name)
    digest = hashlib.sha256()
    before = path.stat()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    after = path.stat()
    fields = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    if any(getattr(before, k) != getattr(after, k) for k in fields):
        raise ValueError('file changed during hashing')
    return dict(size=after.st_size, sha256=digest.hexdigest())


def manifest(revision, names):
    if not isinstance(revision, str) or not revision.strip() or not names:
        raise ValueError('revision label and files required')
    return dict(version=1, revision=revision,
                files={name: record(name) for name in sorted(set(names))})


def selftest():
    def check(ok):
        if not ok:
            raise RuntimeError('self-test failed')
    for percent, expected in [(59,0),(60,1),(74,1),(75,2),(84,2),(85,3),
                              (89,3),(90,4),(100,4)]:
        check(level(percent) == expected)
    good = metric(100, 80, 80, 0)
    full = metric(100, 0, 0, 0)
    for pair in ([good, full], [full, good], [good, metric(100,80,80,55)]):
        check(decision(pair)['blocked'])
    check(not decision([good, good])['blocked'])
    check(not metric(100, 50, 40, 41)['fits'])
    check(metric(100, 50, 40, 0)['current'] == 56)
    try:
        metric(0, 0, 0, 0)
    except ValueError:
        return
    raise RuntimeError('unknown capacity accepted')


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='cmd', required=True)
    for name in ('health', 'guard'):
        sub = commands.add_parser(name)
        sub.add_argument('--target', action='append', default=[])
        for flag in ('--peak-mib', '--peak-files'):
            sub.add_argument(flag, type=int, default=0, required=name == 'guard')
    sub = commands.add_parser('manifest')
    sub.add_argument('revision')
    sub.add_argument('names', nargs='+')
    commands.add_parser('verify')
    commands.add_parser('selftest')
    args = parser.parse_args()
    if args.cmd == 'manifest':
        print(json.dumps(manifest(args.revision, args.names), sort_keys=True))
    elif args.cmd == 'verify':
        data = json.load(sys.stdin)
        if not isinstance(data['files'], dict) or data != manifest(data['revision'], data['files']):
            raise ValueError('manifest mismatch')
        print('Listed files match')
    elif args.cmd == 'selftest':
        selftest()
        print('Capacity tests passed')
    else:
        if min(args.peak_mib, args.peak_files) < 0:
            parser.error('negative demand')
        results = inspect(args.target, args.peak_mib, args.peak_files)
        print(json.dumps(results, indent=2))
        if args.cmd == 'guard' and any(v['blocked'] for v in results.values()):
            return 1
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        sys.exit('CWRP check failed: ' + str(error))
