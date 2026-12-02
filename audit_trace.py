"""Usage: python audit_trace.py path/to/github-run-logs.zip"""
import argparse
import collections
import json
from pathlib import Path
import re
import zipfile


def value(log, name):
    match = re.search(r"^.+?Z " + name + r"=(.+)$", log, re.MULTILINE)
    if not match:
        raise ValueError(f"Missing {name}")
    return json.loads(match[1])


def audit(archive, matrix):
    jobs = {}
    requests = collections.Counter()
    available = collections.defaultdict(set)
    native_hits = 0
    unidentified = {}
    with zipfile.ZipFile(archive) as logs:
        for filename in logs.namelist():
            match = re.search(r"_(r\d+) ", filename)
            if not match or "/" in filename:
                continue
            slot = match[1]
            family = matrix[slot]["key"]
            log = logs.read(filename).decode(errors="replace")
            items = value(log, "STUDY_KEY_COUNTS")
            seed = set(value(log, "STUDY_INITIAL_RESULTS"))
            stats = {key: int(count) for key, count in
                     re.findall(r"Z (direct_cache_hit|preprocessed_cache_hit|cache_miss)\t(\d+)", log)}
            gap = sum(stats.values()) - sum(items.values())
            if len(stats) != 3 or gap < value(log, "STUDY_UNRESOLVED") or gap < 0:
                raise ValueError(f"Inconsistent compiler counters in {slot}")
            if gap:
                unidentified[slot] = gap
            jobs[slot] = items
            available[family].update(seed)
            requests.update({(family, key): n for key, n in items.items()})
            native_hits += stats["direct_cache_hit"] + stats["preprocessed_cache_hit"]
    if jobs.keys() != matrix.keys():
        raise ValueError("Incomplete matrix")
    paired_overlap = {}
    for slot, row in matrix.items():
        donor = row["donor"]
        if donor != slot:
            paired_overlap[f"{donor}/{slot}"] = len(jobs[slot].keys() & jobs[donor].keys())
    # Give every family unlimited retention and free access to its observed seed.
    # A key absent from that seed must still be compiled on its first request.
    ceiling = sum(count - int(key not in available[family])
                  for (family, key), count in requests.items())
    return {"jobs": len(jobs), "identified_calls": sum(requests.values()), "unidentified_calls": unidentified,
            "within_job_repeat_calls": sum(sum(v.values()) - len(v) for v in jobs.values()),
            "cross_job_key_overlaps": paired_overlap,
            "resolved_call_hit_ceiling": ceiling,
            "optimistic_total_hit_ceiling": ceiling + sum(unidentified.values()),
            "observed_hits": native_hits}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log_zip", type=Path)
    args = parser.parse_args()
    rows = json.loads(Path(__file__).with_name("matrix-46895172595.json").read_text())
    print(json.dumps(audit(args.log_zip, {r["slot"]: r for r in rows}), indent=2))

