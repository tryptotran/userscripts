# Agent instructions

## Workspace resilience (CWRP v1.0)

- For substantial sessions, check free space and inodes on the actual working and temporary filesystems at start and milestone close. Repeat before and after large installs, parallel builds or renders. Use `df -h . /tmp` and `df -i . /tmp` where supported, including separate output volumes. Estimate peak demand. Treat unavailable readings as unknown. Skip trivial edits and keep healthy checks quiet.
- Use the highest reported utilization. Below 60% proceed normally, at 60% identify accumulation, at 75% reclaim verified disposable files before heavy work, at 85% suspend intensive work, and at 90% limit work to preservation and recovery. Stop sooner if expected demand exceeds available capacity.
- `health:` is read-only. Report resource constraints, branch and integration drift, and recovery gaps. `preserve:` requests a verified checkpoint outside the executor within existing permissions. Record the revision, unique editable assets, dependency versions, reproduction steps and outstanding gaps in the project handoff. A preview is insufficient. Distinguish a verified copy from a tested restore. Test restoration for major milestones where feasible.
- Coordinate parallel work, reuse compatible tools and isolate outputs. Retire superseded copies only after checking for unique edits. Clean up only verified, idle, disposable outputs created by this workflow when authorized. Never infer disposability from age. Protect originals, uncommitted work, shared caches and uncertain files. Ask before any destructive recovery or reset.
- On startup failure record the environment and exact error, avoid repeated retries, verify independent checkpoints and seek data-preserving recovery first. These instructions grant no additional write, publication or deployment permissions.

Keep original script sources and any required build instructions. Exclude browser profiles, credentials and private test data from checkpoints.

### Running CWRP-02

From the repository root, use `python3 -B cwrp.py health` for local capacity and `python3 -B cwrp.py selftest` for boundary tests. Before heavy work, run `python3 -B cwrp.py guard --peak-mib M --peak-files N --target DIR` with the estimated additional peak and existing output directory. Repeat --target for other volumes. Stop heavy work on nonzero exit, investigate unknowns, reclaim only authorized outputs or reduce demand, then recheck. The guard blocks projected usage from 75% and above. It does not limit read-only checks or preservation. Use `python3 -B cwrp.py --help` for explicit-file manifest and restore verification. Keep manifests private and separate from the restored copy. Never include credentials.
