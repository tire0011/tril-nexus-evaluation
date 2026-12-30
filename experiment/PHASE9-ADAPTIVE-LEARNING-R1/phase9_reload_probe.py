"""Fresh-process reload probe for Phase 9 persistence testing.
Loads a persisted library+utilities JSON and re-runs a probe with complete vs
adaptive selection. Invoked as a subprocess by phase9_adaptive.py."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phase9_adaptive as P9

def main():
    ppath, kind, param, k = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    data = json.load(open(ppath))
    library = data["library"]                      # body_ast as nested JSON lists
    tracker = P9.UtilityTracker.from_json(data["utilities"])
    rC = P9.synth_general(kind, param, library, timeout_ms=P9.TIMEOUT_MS)
    selD = P9.resolve_selection(tracker.topk_names(library, k), library)
    rD = P9.synth_general(kind, param, selD, timeout_ms=P9.TIMEOUT_MS)
    out = {"lib_size": len(library),
           "reload_complete_s": rC["seconds"], "reload_complete_solved": rC["solved"],
           "reload_adaptive_s": rD["seconds"], "reload_adaptive_solved": rD["solved"],
           "reload_adaptive_sel": len(selD),
           "reload_adaptive_used": rD.get("lib_used", [])}
    print("JSON_RESULT:" + json.dumps(out))

main()
