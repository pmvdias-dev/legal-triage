import pathlib, sys
from app import graph as G, kb
from app.extract_text import extract_text
from app.llm import usage_var

path = pathlib.Path(sys.argv[1])
text = extract_text(path.read_bytes(), path.suffix.lower())
usage_var.set({"in": 0, "out": 0, "calls": 0})
kb.ensure_index()
state = G.initial_state("local", path.name, text)
for step in G.graph.stream(state, {"recursion_limit": 50}, stream_mode="updates"):
    for node, out in step.items():
        print(f"[{node}]", {k: (v if len(str(v)) < 200 else str(v)[:200] + "…") for k, v in out.items()})
print("USAGE", usage_var.get())
