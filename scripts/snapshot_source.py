"""Copy only pinned code and tests; never import the live IRIS installation."""
import argparse
import ast
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "1ef693859ad9ab3f2c124ea03bc56102953b68fa"
TESTS = "test_wave18_hotfix2_provider_e2e test_wave18_host_evidence test_unified_approval_contract test_wave18_todo_product test_wave18_delegate_execution test_wave18_tool_surface_compact test_wave18_clarify_product test_wave18_skill_product test_wave17_memory test_iris_routines".split()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("repository", type=Path)
    p.add_argument("--destination", type=Path, required=True)
    args = p.parse_args()
    def git(*parts):
        return subprocess.check_output(["git", "-C", str(args.repository), *parts])
    paths = git("ls-tree", "-r", "--name-only", COMMIT, "iris").decode().splitlines()
    paths = [x for x in paths if x.endswith(".py") and not any(part in x for part in ("/benchmark/", "/benchmarks/"))]
    paths += ["tests/" + t + ".py" for t in TESTS]
    dest = args.destination.resolve() / COMMIT
    records = []
    tests = []
    for name in sorted(paths):
        data = git("show", f"{COMMIT}:{name}")
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() != data:
            raise RuntimeError(f"Pinned snapshot was modified: {name}")
        if not target.exists():
            target.write_bytes(data)
            target.chmod(0o444)
        records.append({"path": name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
        if name.startswith("tests/"):
            for node in ast.walk(ast.parse(data)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                    tests.append({"file": name, "symbol": node.name, "line": node.lineno, "end_line": node.end_lineno, "source_commit": COMMIT, "purpose": ast.get_docstring(node) or node.name, "execution_status": "NOT_RUN", "use": "contract evidence; negative fixtures are not assistant targets"})
    manifest = {"source_commit": COMMIT, "observed_head": git("rev-parse", "HEAD").decode().strip(), "working_tree_status": git("status", "--porcelain=v1").decode(), "snapshot_path": str(dest), "scope": "tracked iris Python source plus 10 named test files; no user stores or execution logs", "files": records}
    (ROOT / "contracts").mkdir(exist_ok=True)
    for name, value in (("source_manifest.json", manifest), ("test_evidence_index.json", tests)):
        (ROOT / "contracts" / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"snapshot": str(dest), "files": len(records), "test_cases": len(tests), "source_commit": COMMIT, "observed_head": manifest["observed_head"]}))

if __name__ == "__main__":
    main()
