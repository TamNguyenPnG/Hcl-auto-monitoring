# Git clean filter: strips outputs/execution counts from a notebook read on stdin.
import sys, json
nb = json.load(sys.stdin)
for c in nb.get("cells", []):
    if c.get("cell_type") == "code":
        c["outputs"] = []
        c["execution_count"] = None
nb.get("metadata", {}).pop("widgets", None)
sys.stdout.write(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
