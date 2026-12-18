"""Interactive view of the same checker used by the CLI."""

import json
from html import escape

import streamlit as st

from checker import EXAMPLES, check, claims

st.set_page_config(page_title="Grounded or Not", page_icon="🔎", layout="wide")
st.html("""
<style>
.block-container {max-width: 1050px; padding-top: 3.6rem; padding-bottom: 3rem}
.review {border-top: 1px solid #8895a54d; padding: 16px 0; overflow-wrap: anywhere}
.review strong {font-size: 1.12rem}
.review span {display: inline-block; margin-right: 12px; padding: 2px 9px;
              font-weight: 600; border-radius: 5px; font-size: .9rem}
.supported {color: #096145; background: #dcf6eb}
.unsupported {color: #814400; background: #fff0cc}
.contradicted {color: #a12138; background: #ffe3e7}
.review blockquote {margin: 9px 0; padding: 0 0 0 12px; border-left: 3px solid #8196bb}
</style>
""")

cases = json.loads((EXAMPLES / "cases.json").read_text(encoding="utf-8"))
answers = {case["name"]: case["answer"] for case in cases}
state = st.session_state


def load_example():
    state.policy = (EXAMPLES / "reference.txt").read_text(encoding="utf-8").strip()
    state.answer = answers[state.example]
    state.required = ""


if "example" not in state:
    state.example = "Mixed"
    load_example()

title, picker = st.columns([3, 1])
title.title("Grounded or Not")
title.write("Which claims in an AI answer does the policy support?")
picker.selectbox("Load example", answers.keys(), key="example", on_change=load_example)
picker.button("Reset example", on_click=load_example)

left, right = st.columns(2)
policy = left.text_area("Reference policy", key="policy", height=196, max_chars=10000)
answer = right.text_area("AI answer", key="answer", height=196, max_chars=3000)
with st.expander("Required facts (optional)"):
    required = st.text_area("One policy fact per line", key="required", max_chars=2000)

st.caption("Click outside a field to update the results. Use sample or non-sensitive text.")
if not claims(policy) or not claims(answer):
    st.warning("Enter both a reference policy and an answer to compare them.")
    st.stop()

facts = [line.strip() for line in required.splitlines() if line.strip()]
report = check(policy, answer, facts)
st.subheader("Claim review")
rows = []
for item in report["claims"]:
    label = item["verdict"]
    evidence = item["evidence"]
    row = (
        f'<div class="review"><span class="{label.lower()}">{label.title()}</span>'
        f'<strong>{escape(item["claim"])}</strong>'
    )
    if evidence:
        row += f'<blockquote>Closest policy text · {escape(evidence)}</blockquote>'
    rows.append(row + f'<div>{escape(item["reason"])}</div></div>')
st.html("".join(rows))

if facts:
    if report["missing"]:
        st.subheader("Missing required facts")
        for fact in report["missing"]:
            st.text(fact)
    else:
        st.success("All required facts have a supported match.")

st.caption("Matching uses wording, numbers and negation. Paraphrases and complex conditions can fool it. "
           "[View the code on GitHub](https://github.com/nibodhdaware/grounded-or-not)")
