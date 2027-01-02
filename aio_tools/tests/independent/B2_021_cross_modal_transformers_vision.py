"""Independent solutions of B2-021-cross-modal-transformers-vision, written from the statements and lessons alone."""

SOLUTIONS = {
    "B2-021-p24": [("opus: only what the words say, with loops over the tuples", """\
def audit_cross_modal_sources(trace):
    expected = {
        "q_source": "image_tokens",
        "k_source": "graph_tokens",
        "v_source": "graph_tokens",
        "score_shape": ("B", "N_image", "N_graph"),
        "split_disjoint": True,
        "binary_valid_node_masked_adjacency": True,
        "target_derived_edges": False,
    }
    violations = []

    valid = trace["valid_nodes"]
    bad_edges = []
    for i, row in enumerate(trace["adjacency"]):
        for j, entry in enumerate(row):
            if entry != 0 and not (valid[i] and valid[j]):
                bad_edges.append((i, j))
    if bad_edges:
        violations.append({
            "code": "invalid-padded-edge",
            "affected_semantics": "a real node exchanges messages with a node that does not exist",
            "repair": f"set the adjacency entries {bad_edges} to 0",
        })

    leaked = [name for name in trace["optimizer_ids"] if name in trace["heldout_ids"]]
    if leaked:
        violations.append({
            "code": "heldout-optimizer-id",
            "affected_semantics": "held-out graphs are trained on, so their score says nothing about new graphs",
            "repair": f"remove {leaked} from optimizer_ids",
        })

    wrong = [key for key in ("q_source", "k_source", "v_source", "score_shape") if trace[key] != expected[key]]
    if wrong:
        violations.append({
            "code": "reversed-qkv",
            "affected_semantics": "the graph tokens are updated from the image, not the image from the graph",
            "repair": "; ".join(f"set {key} to {expected[key]!r}" for key in wrong),
        })

    return {"ok": not violations, "violations": tuple(violations), "expected": expected}


before = repr(trace)
report = audit_cross_modal_sources(trace)
assert repr(trace) == before
assert report["ok"] is False and len(report["violations"]) == 3
print(report)
"""), ("opus: arrays and sets; the codes in another order; the repair as data", """\
import numpy as np


def audit_cross_modal_sources(trace):
    wanted = dict(q_source="image_tokens", k_source="graph_tokens", v_source="graph_tokens",
                  score_shape=("B", "N_image", "N_graph"))
    found = {}
    if any(trace[key] != value for key, value in wanted.items()):
        found["reversed-qkv"] = ("which tokens are updated, and from which facts", dict(wanted))

    leaked = set(trace["optimizer_ids"]) & set(trace["heldout_ids"])
    if leaked:
        kept = tuple(name for name in trace["optimizer_ids"] if name not in leaked)
        found["heldout-optimizer-id"] = ("the held-out graphs no longer test the model", {"optimizer_ids": kept})

    table = np.array(trace["adjacency"])
    real = np.array(trace["valid_nodes"], dtype=bool)
    repaired = table * np.outer(real, real)
    if not np.array_equal(table, repaired):
        rows = tuple(tuple(row) for row in repaired.tolist())
        found["invalid-padded-edge"] = ("messages to or from padding", {"adjacency": rows})

    violations = tuple({"code": code, "affected_semantics": meaning, "repair": repair}
                       for code, (meaning, repair) in found.items())
    expected = {**wanted, "split_disjoint": True, "binary_valid_node_masked_adjacency": True,
                "target_derived_edges": False}
    return {"ok": len(violations) == 0, "violations": violations, "expected": expected}


report = audit_cross_modal_sources(trace)
print(report)
""")],
}
