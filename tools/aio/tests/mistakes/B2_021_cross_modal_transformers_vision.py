"""Mistakes that students make in B2-021; read by `cases-check`, never run."""

MISTAKES = {
    "B2-021-p24": [
        ("only the rows of padded nodes are looked at", " and all(adjacency[j][i] == 0 for j in range(n))", ""),
        ("only the columns of padded nodes are looked at", "all(adjacency[i][j] == 0 for j in range(n)) and ", ""),
        ("an edge from a padded node to itself passes",
         "(all(adjacency[i][j] == 0 for j in range(n)) and all(adjacency[j][i] == 0 for j in range(n)))",
         "all(adjacency[i][j] == adjacency[j][i] == 0 for j in range(n) if j != i)"),
        ("an edge between two padded nodes passes",
         "(all(adjacency[i][j] == 0 for j in range(n)) and all(adjacency[j][i] == 0 for j in range(n)))",
         "all(adjacency[i][j] == adjacency[j][i] == 0 for j in range(n) if valid[j])"),
        ("the last node is taken for the only padded one", "valid[i] or (", "valid[i] or i != n - 1 or ("),
        ("only the first padded node is looked at", "valid[i] or (", "valid[i] or i != valid.index(False) or ("),
        ("one report for each padded node at fault",
         "    if not (binary and padded_clear and target_free):\n",
         ("    for i in range(n):\n"
         "        if valid[i] or not (any(adjacency[i]) or any(row[i] for row in adjacency)):\n"
         "            continue\n")),
        ("only the last optimizer ID is looked at", 'set(trace["optimizer_ids"]) &', 'set(trace["optimizer_ids"][-1:]) &'),
        ("only the first held-out ID is looked for", '& set(trace["heldout_ids"])', '& set(trace["heldout_ids"][:1])'),
        ("held-out IDs are told by their name", 'set(trace["optimizer_ids"]) & set(trace["heldout_ids"])',
         '{name for name in trace["optimizer_ids"] if "heldout" in name}'),
        ("one report for each held-out ID", "    if not split_disjoint:\n", "    for name in heldout_optimizer:\n"),
        ("the source of the queries is not looked at", 'trace.get("q_source") == expected["q_source"]', "True"),
        ("the source of the keys is not looked at", 'trace.get("k_source") == expected["k_source"]', "True"),
        ("the source of the values is not looked at", 'trace.get("v_source") == expected["v_source"]', "True"),
        ("the shape of the scores is not looked at", 'tuple(trace.get("score_shape", ())) == expected["score_shape"]',
         "True"),
        ("every trace is called invalid", '"ok": not violations', '"ok": False'),
        ("the supplied faults are reported for every trace", "if not directional:", "if True:"),
        ("a list of violations", "tuple(violations)", "violations"),
        ("only the first fault is reported", "tuple(violations)", "tuple(violations[:1])"),
        ("the sources of the trace are returned as the expected ones", '"expected": expected}',
         '"expected": {**expected, "q_source": trace["q_source"]}}'),
        ("the trace is repaired in place", '    return {"ok"',
         '    trace["optimizer_ids"] = trace["train_ids"]\n    return {"ok"'),
    ],
}
