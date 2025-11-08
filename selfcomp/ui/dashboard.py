"""Streamlit dashboard for lineage and contract inspection."""

from __future__ import annotations

import glob
import json
from pathlib import Path

import streamlit as st


def load_runs(root: Path):
    return sorted(root.glob("run_*"), key=lambda p: p.name, reverse=True)


def main() -> None:
    st.set_page_config(page_title="Self-Comp AI", layout="wide")
    root = Path("selfcomp/logs")
    runs = load_runs(root)
    if not runs:
        st.warning("No runs recorded yet.")
        return
    run = st.selectbox("Run", runs, format_func=lambda p: p.name)
    baseline = json.loads((run / "baseline.json").read_text())
    st.metric("Baseline score", f"{baseline['score']:.2f}")

    cand_files = sorted(glob.glob(str(run / "candidates" / "*.json")))
    scores, gens = [], []
    for cf in cand_files:
        payload = json.loads(Path(cf).read_text())
        stage_payload = payload.get("payload", {})
        full = stage_payload.get("full")
        if full:
            scores.append(full.get("score", 0))
            gens.append(payload.get("gen"))
    if scores:
        st.line_chart({"score": scores})

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Latest candidate")
        if cand_files:
            st.json(json.loads(Path(cand_files[-1]).read_text()))
    with col2:
        st.subheader("Accepted contracts")
        for contract_file in sorted((run / "accepted").glob("*/contract.json")):
            st.json(json.loads(contract_file.read_text()))


if __name__ == "__main__":
    main()
