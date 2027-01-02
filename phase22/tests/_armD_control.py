
import json, sys
sys.path.insert(0, '<eval-workspace>\\phase21\\upstream-r2r2r1\\NEXUS-167R12')
import importlib.util
spec = importlib.util.spec_from_file_location("hyp", '<eval-workspace>\\phase21\\upstream-r2r2r1\\NEXUS-167R12\\hypothesis_runtime.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
obs = json.loads(sys.stdin.read())
rt = m.DiscoveryRuntime()
exps = [dict(id=o["id"], tokens=o["tokens"], before=o["before"], after=o["after"]) for o in obs]
rep = rt.discover(exps, selector=None, selector_name="compatibility_only_control", case_id="arm-D")
out = {"report": rep, "predictions": {}}
for q in json.loads(open('<eval-workspace>\\phase22\\protocol\\_armD_queries.json', encoding="utf-8").read()):
    if q["probe"] == "controlled_tokens":
        out["predictions"][q["qid"]] = rt.predict_sentence(q["tokens"])
    else:
        out["predictions"][q["qid"]] = rt.equivalent(q["tokens_a"], q["tokens_b"])
print(json.dumps(out))
