"""Streamlit dashboard for accepted generation layers."""

from __future__ import annotations

import glob
import json
from pathlib import Path

import pandas as pd
import streamlit as st
import altair as alt

st.set_page_config(page_title="Self-Comp AI — Improvements", layout="wide")
LOG_ROOT = Path("selfcomp/logs")

runs = sorted(LOG_ROOT.glob("run_*"), key=lambda p: p.stat().st_mtime, reverse=True)
run = st.selectbox("Run", runs, format_func=lambda p: p.name) if runs else None
if not run:
    st.warning("No runs found in selfcomp/logs/.")
    st.stop()

baseline = json.loads((run / "baseline.json").read_text())
accepted_dirs = sorted((run / "accepted").glob("*"), key=lambda p: int(p.name))
cand_files = sorted((run / "candidates").glob("*.json"))

gens, scores, layers, deltas, runtimes = [], [], [], [], []
best = baseline.get("score", 0.0)

for ad in accepted_dirs:
    contract = json.loads((ad / "contract.json").read_text())
    gen = int(ad.name)
    candidate_score = contract["score"].get("candidate", best)
    runtime_ms = contract["tests"].get("public", {}).get("runtime_ms")
    gens.append(gen)
    scores.append(candidate_score)
    deltas.append(candidate_score - contract["score"].get("baseline", best))
    runtimes.append(runtime_ms)
    strat = None
    match = [p for p in cand_files if p.stem.startswith(f"{gen}_")]
    if match:
        try:
            payload = json.loads(Path(match[0]).read_text())
            strat = payload.get("payload", {}).get("strategy") or payload.get("strategy")
        except Exception:
            strat = None
    layers.append(strat or "accepted")

st.title("Self-Comp AI — Improvement Layers")

if gens:
    avg_score = sum(scores) / len(scores)
    base_score = baseline.get("score", 1.0) or 1.0
    avg_delta_pct = ((avg_score - base_score) / base_score) * 100
    st.sidebar.header("Summary")
    st.sidebar.markdown(
        f"**Δ {avg_delta_pct:+.1f}% average improvement over {len(gens)} generations**"
    )
else:
    st.sidebar.info("No accepted generations yet.")

colA, colB = st.columns([2, 1], gap="large")

with colA:
    st.subheader("Score across accepted generations")
    if gens:
        df = pd.DataFrame(
            {
                "gen": gens,
                "score": scores,
                "runtime": runtimes,
                "layer": layers,
            }
        )
        line_data = df.melt(id_vars=["gen"], value_vars=["score", "runtime"], var_name="metric", value_name="value")
        line_chart = (
            alt.Chart(line_data)
            .mark_line(point=False)
            .encode(
                x="gen:Q",
                y="value:Q",
                color=alt.Color("metric:N", title="Metric"),
            )
        )
        points = (
            alt.Chart(df)
            .mark_circle(size=90)
            .encode(
                x="gen:Q",
                y="score:Q",
                color=alt.Color("layer:N", title="Layer"),
                tooltip=["gen", "score", "runtime", "layer"],
            )
        )
        st.altair_chart((line_chart + points).interactive(), use_container_width=True)
    else:
        st.info("No accepted generations yet.")

    st.subheader("Accepted generations")
    st.dataframe(
        {
            "gen": gens,
            "score": [round(s, 2) for s in scores],
            "Δscore": [round(d, 2) for d in deltas],
            "runtime_ms": [round(r if r is not None else 0, 2) for r in runtimes],
            "layer": layers,
        }
    )

with colB:
    st.subheader("Baseline")
    st.metric("Baseline score", round(baseline.get("score", 0.0), 2))
    if gens:
        pick = st.selectbox("Inspect accepted gen", gens)
        sel_dir = run / "accepted" / str(pick)
        st.caption("contract.json")
        st.json(json.loads((sel_dir / "contract.json").read_text()))
        diff_path = sel_dir / "diff.patch"
        if diff_path.exists():
            st.caption("diff.patch")
            st.code(diff_path.read_text(), language="diff")
