"""
app.py – Smart University Academic Advisor (Streamlit front-end)
================================================================
Creativity-bonus application. EVERY decision shown here (eligibility, risk, graduation,
recommendations, pathway, advisor alerts) comes from the HermiT reasoner via reasoner_service.py.
The app never calculates those answers itself: it only displays them and explains which
ontology rule produced them.

Run:   streamlit run app.py
"""

import json
import copy
from pathlib import Path

import streamlit as st

import reasoner_service as rs

ROOT = Path(__file__).resolve().parent.parent
FALLBACK_JSON = ROOT / "Dataset" / "inferred_results.json"

st.set_page_config(page_title="Smart Academic Advisor", page_icon="🎓", layout="wide")

# --------------------------------------------------------------------------- styling
st.markdown("""
<style>
.badge{display:inline-block;padding:3px 10px;margin:2px 4px 2px 0;border-radius:12px;font-size:0.85rem;font-weight:600}
.b-red{background:#fde2e1;color:#a61b1b}.b-green{background:#dcf5e3;color:#16683a}
.b-blue{background:#dde9fb;color:#1b4f9c}.b-amber{background:#fff1d6;color:#8a5a00}
.b-grey{background:#eceff3;color:#4a5361}
.small{font-size:0.85rem;color:#5b6573}
.rule{font-family:monospace;font-size:0.82rem;background:#f5f7fa;padding:6px 8px;border-radius:6px;display:block;margin:4px 0}
</style>""", unsafe_allow_html=True)


def badge(text, color):
    return f'<span class="badge b-{color}">{text}</span>'


# --------------------------------------------------------------------------- reasoning (cached)
@st.cache_data(show_spinner=False)
def run_reasoning(changes_json: str) -> dict:
    """Run HermiT for a given set of changed facts. Cached by the JSON text of the changes."""
    return rs.reason(json.loads(changes_json))


def get_results(changes: dict) -> tuple[dict, str]:
    if rs.JAVA:
        with st.spinner("HermiT reasoner is classifying the ontology…"):
            return run_reasoning(json.dumps(changes, sort_keys=True)), "live"
    return json.loads(FALLBACK_JSON.read_text(encoding="utf-8")), "offline"


# --------------------------------------------------------------------------- session state
if "changes" not in st.session_state:
    st.session_state.changes = {}          # what-if facts applied on top of the OWL file
if "registrations" not in st.session_state:
    st.session_state.registrations = []    # approved registration requests

base, mode = get_results({})
res, _ = get_results(st.session_state.changes) if st.session_state.changes else (base, mode)

C = base["courses"]


def ctitle(c):
    return f'{C[c]["code"]} {C[c]["title"]}' if c in C else c


# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("🎓 Smart Academic Advisor")
    st.caption("OWL ontology + HermiT reasoner")
    if mode == "live":
        st.success(f"Live reasoning with HermiT\n\nJava: `{rs.JAVA}`")
    else:
        st.warning("Java not found: showing results exported by `export_results.py`. "
                   "What-if changes need Java (see README).")
    if res.get("inconsistent"):
        st.error("The current scenario makes the ontology INCONSISTENT.")
    students = sorted(res["students"] or base["students"])
    sid = st.selectbox("Select student", students,
                       format_func=lambda s: f'{s} ({(res["students"].get(s) or base["students"][s])["id"]})')
    if st.session_state.changes:
        st.info("Scenario modified: " + ", ".join(st.session_state.changes))
        if st.button("↺ Reset to original facts"):
            st.session_state.changes = {}
            st.rerun()

if res.get("inconsistent"):
    st.error("HermiT reports the ontology as inconsistent under the current changes. Reset the scenario.")
    st.stop()

S = res["students"][sid]
prog = res["programs"].get(S["program"], {"title": S["program"], "required": []})

st.header(S["name"])
st.markdown(f'<span class="small">ID {S["id"]} · {prog["title"]} · Advisor: '
            f'{res["advisors"].get(S["advisor"], {}).get("name", "—") if S["advisor"] else "—"} · '
            f'GPA: {S["gpa"] if S["gpa"] is not None else "not recorded"} · '
            f'Record: {"closed (complete)" if S["record_closed"] else "OPEN (incomplete)"}</span>',
            unsafe_allow_html=True)

tabs = st.tabs(["📋 Overview", "✅ Eligibility & Recommendations", "📝 Registration Request",
                "🎓 Graduation Progress", "🗺️ Academic Pathway", "👩‍🏫 Advisor Dashboard",
                "🔁 What-if (change a fact)"])

# =========================================================================== 1. Overview
with tabs[0]:
    st.subheader("Inferred academic status")
    st_ = S["status"]
    b = []
    if st_["AcademicRisk"]:            b.append(badge("⚠ Academic Risk", "red"))
    if st_["LowGPAStudent"]:           b.append(badge("Low GPA (< 2.0)", "red"))
    if st_["FailedCoreCourseStudent"]: b.append(badge("Failed core course", "red"))
    if st_["GoodStanding"]:            b.append(badge("Good Standing", "green"))
    if st_["HonorsStudent"]:           b.append(badge("Honors (≥ 3.5)", "green"))
    if st_["GraduationCandidate"]:     b.append(badge("🎓 Graduation Candidate", "blue"))
    if st_["AdvancedStandingStudent"]: b.append(badge("Advanced Standing", "blue"))
    if st_["MultidisciplinaryStudent"]:b.append(badge("Multidisciplinary", "amber"))
    st.markdown(" ".join(b) or badge("No status class inferred", "grey"), unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Courses passed", len(S["passed"]))
    c2.metric("Eligible courses (inferred)", len(S["eligible_for"]))
    c3.metric("Recommended courses (inferred)", len(S["recommended"]))

    st.subheader("Why? (the rules that fired)")
    if st_["FailedCoreCourseStudent"]:
        st.markdown(f'<span class="rule">FailedCoreCourseStudent ≡ Student ⊓ ∃hasFailedCourse.CoreCourse</span>'
                    f'Failed core course(s): {", ".join(ctitle(c) for c in S["failed"] if C[c]["CoreCourse"])}',
                    unsafe_allow_html=True)
    if st_["LowGPAStudent"]:
        st.markdown(f'<span class="rule">LowGPAStudent ≡ Student ⊓ studentGPA some decimal[&lt; 2.0]</span>GPA = {S["gpa"]}',
                    unsafe_allow_html=True)
    if st_["AcademicRisk"]:
        st.markdown('<span class="rule">AcademicRisk ≡ LowGPAStudent ⊔ FailedCoreCourseStudent</span>', unsafe_allow_html=True)
    noncore_failed = [c for c in S["failed"] if not C[c]["CoreCourse"]]
    if noncore_failed:
        st.markdown(f'Failed **elective** (non-core): {", ".join(ctitle(c) for c in noncore_failed)}. '
                    f'This does **not** trigger AcademicRisk, because the rule only counts CoreCourse.')
    if st_["MultidisciplinaryStudent"]:
        st.markdown('<span class="rule">studiedInDepartment ← hasPassedCourse ∘ offeredByDepartment (property chain)</span>'
                    f'Departments: {", ".join(S["studied_in_departments"])}', unsafe_allow_html=True)
    if not S["record_closed"]:
        st.warning("This record is OPEN (no closure axiom). Under the Open World Assumption the reasoner "
                   "cannot prove which courses the student has NOT passed, so no recommendations are inferred.")

    with st.expander("All classes HermiT placed this student in"):
        st.write(", ".join(S["inferred_classes"]))
    with st.expander("Asserted academic record (input facts)"):
        st.write("**Passed:**", ", ".join(ctitle(c) for c in S["passed"]) or "—")
        st.write("**Outstanding failures:**", ", ".join(ctitle(c) for c in S["failed"]) or "—")

# =========================================================================== 2. Eligibility
with tabs[1]:
    st.subheader("Course eligibility (inferred by HermiT)")
    st.caption("A student is placed in EligibleFor_X when they passed EVERY modeled prerequisite of X. "
               "Recommended = eligible AND not yet passed.")
    rows = []
    for c in sorted(C, key=lambda x: (C[x]["semester"], C[x]["code"])):
        prereqs = C[c]["direct_prerequisites"]
        if c in S["passed"]:
            status = "✔ Passed"
        elif c in S["recommended"]:
            status = "⭐ Recommended"
        elif c in S["eligible_for"]:
            status = "Eligible"
        else:
            status = "✖ Not eligible"
        missing = [p for p in prereqs if p not in S["passed"]]
        rows.append({"Course": ctitle(c), "Semester": C[c]["semester"],
                     "Prerequisites": ", ".join(C[p]["code"] for p in prereqs) or "—",
                     "Missing prerequisites": ", ".join(C[p]["code"] for p in missing) if c not in S["eligible_for"] and prereqs else "",
                     "Reasoner status": status})
    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.subheader("⭐ Recommendations for next semester")
    if S["recommended"]:
        for c in sorted(S["recommended"], key=lambda x: C[x]["semester"]):
            st.markdown(f"- **{ctitle(c)}** ({C[c]['credits']} credit hours) · "
                        f"{'core requirement' if c in prog['required'] else 'elective'}")
    else:
        st.info("No recommendation could be inferred.")

# =========================================================================== 3. Registration
with tabs[2]:
    st.subheader("Registration request workflow")
    st.caption("The student requests a course. The decision uses the reasoner's inferred "
               "`isEligibleFor` property; the app only applies that decision.")
    options = [c for c in C if c not in S["passed"]]
    req = st.selectbox("Course to register", options, format_func=ctitle, key=f"req_{sid}")
    if st.button("Submit registration request", type="primary"):
        eligible = req in S["isEligibleFor_property"]          # decision = reasoner output only
        if eligible:
            st.success(f"APPROVED: {sid} is registered in {ctitle(req)}.")
            why = ("Student ⊑ isEligibleFor value " + req + "  (entry course)") if not C[req]["direct_prerequisites"] \
                else (f"EligibleFor_{req} ≡ Student ⊓ " + " ⊓ ".join(f"hasPassedCourse value {p}" for p in C[req]["direct_prerequisites"]))
            st.markdown(f'<span class="rule">Inferred by HermiT: {sid} isEligibleFor {req}<br>Rule: {why}</span>',
                        unsafe_allow_html=True)
            st.session_state.registrations.append({"Student": sid, "Course": ctitle(req), "Decision": "Approved"})
        else:
            missing = [ctitle(p) for p in C[req]["direct_prerequisites"] if p not in S["passed"]]
            st.error(f"REJECTED: HermiT did not infer `{sid} isEligibleFor {req}`.")
            st.write("Missing prerequisite(s):", ", ".join(missing))
            st.session_state.registrations.append({"Student": sid, "Course": ctitle(req), "Decision": "Rejected"})
    if st.session_state.registrations:
        st.markdown("**Requests this session**")
        st.dataframe(st.session_state.registrations, use_container_width=True, hide_index=True)

# =========================================================================== 4. Graduation
with tabs[3]:
    st.subheader(f'Graduation requirements – {prog["title"]}')
    req_list = prog["required"]
    done = [c for c in req_list if c in S["passed"]]
    st.progress(len(done) / len(req_list) if req_list else 0.0,
                text=f"{len(done)} of {len(req_list)} required courses passed (record view)")
    for c in sorted(req_list, key=lambda x: C[x]["semester"]):
        st.markdown(("✅ " if c in S["passed"] else "⬜ ") + ctitle(c))
    if S["status"]["GraduationCandidate"]:
        st.success("HermiT classified this student as a **GraduationCandidate**.")
    else:
        st.info("HermiT did **not** classify this student as a GraduationCandidate.")
    st.markdown(f'<span class="rule">GraduationCandidate_{S["program"].replace("BSc_", "")} ≡ Student ⊓ '
                f'belongsToProgram value {S["program"]} ⊓ ' +
                " ⊓ ".join(f"hasPassedCourse value {c}" for c in req_list) + "</span>", unsafe_allow_html=True)

# =========================================================================== 5. Pathway
with tabs[4]:
    st.subheader("Academic pathway (prerequisite graph)")
    st.caption("Arrows go from a prerequisite to the course it unlocks. Colours show this student's inferred status.")
    colour = {}
    for c in C:
        if c in S["passed"]: colour[c] = "#bfe8cc"
        elif c in S["failed"]: colour[c] = "#f8c9c6"
        elif c in S["recommended"]: colour[c] = "#bcd4f6"
        elif c in S["eligible_for"]: colour[c] = "#dde9fb"
        else: colour[c] = "#eceff3"
    dot = ['digraph G { rankdir=LR; node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11];']
    for c in C:
        dot.append(f'"{c}" [label="{C[c]["code"]}\\n{C[c]["title"]}" fillcolor="{colour[c]}"];')
    for c in C:
        for p in C[c]["direct_prerequisites"]:
            dot.append(f'"{p}" -> "{c}";')
    dot.append("}")
    st.graphviz_chart("\n".join(dot), use_container_width=True)
    st.markdown(badge("Passed", "green") + badge("Failed", "red") + badge("Recommended / eligible", "blue")
                + badge("Locked", "grey"), unsafe_allow_html=True)
    pick = st.selectbox("Explore a course", list(C), format_func=ctitle)
    c1, c2 = st.columns(2)
    c1.markdown("**Requires (full chain, transitive):**  \n" +
                (", ".join(ctitle(x) for x in C[pick]["all_prior_courses"]) or "nothing"))
    c2.markdown("**Eventually unlocks (inverse + transitive):**  \n" +
                (", ".join(ctitle(x) for x in C[pick]["eventually_unlocks"]) or "nothing"))
    st.markdown(" ".join(filter(None, [
        badge("AdvancedCourse", "blue") if C[pick]["AdvancedCourse"] else "",
        badge("GatewayCourse", "amber") if C[pick]["GatewayCourse"] else "",
        badge("CoreCourse", "green") if C[pick]["CoreCourse"] else badge("Elective", "grey")])),
        unsafe_allow_html=True)

# =========================================================================== 6. Advisor dashboard
with tabs[5]:
    st.subheader("Advisor dashboard")
    for a, v in res["advisors"].items():
        flag = badge("Needs follow-up", "red") if v["AdvisorWithAtRiskStudents"] else badge("No at-risk students", "green")
        st.markdown(f"**{v['name']}** ({a}) {flag}", unsafe_allow_html=True)
    table = []
    for s, v in sorted(res["students"].items()):
        table.append({"Student": s, "Program": v["program"].replace("BSc_", ""), "Advisor": v["advisor"] or "—",
                      "GPA": v["gpa"], "Academic risk": "⚠ YES" if v["status"]["AcademicRisk"] else "",
                      "Graduation candidate": "🎓" if v["status"]["GraduationCandidate"] else "",
                      "Recommended": ", ".join(C[c]["code"] for c in v["recommended"])})
    st.dataframe(table, use_container_width=True, hide_index=True)

# =========================================================================== 7. What-if
with tabs[6]:
    st.subheader("Change a fact and re-run the reasoner")
    st.caption("This edits an in-memory copy of the ontology (the .owl file is untouched), regenerates the "
               "student's closure axiom, and runs HermiT again: the same changed-fact demonstration you do in Protégé.")
    if mode != "live":
        st.warning("Java is required for live what-if reasoning.")
    else:
        orig = base["students"][sid]
        cur = copy.deepcopy(st.session_state.changes.get(sid, {}))
        new_passed = st.multiselect("Passed courses", list(C), default=S["passed"], format_func=ctitle, key=f"p_{sid}")
        new_failed = st.multiselect("Outstanding failed courses", list(C), default=S["failed"], format_func=ctitle, key=f"f_{sid}")
        new_gpa = st.number_input("GPA", 0.0, 4.0, value=float(S["gpa"]) if S["gpa"] is not None else 0.0,
                                  step=0.1, key=f"g_{sid}")
        close = st.checkbox("Record closed (add closure axiom)", value=S["record_closed"], key=f"c_{sid}")
        if st.button("Apply change and re-run HermiT", type="primary"):
            before = S
            ch = {"passed": new_passed, "failed": new_failed, "close_record": close}
            if S["gpa"] is not None or new_gpa > 0:
                ch["gpa"] = round(new_gpa, 2)
            st.session_state.changes[sid] = ch
            after_all, _ = get_results(st.session_state.changes)
            if after_all.get("inconsistent"):
                st.error("Inconsistent ontology: these facts contradict the model.")
            else:
                after = after_all["students"][sid]
                st.session_state.last_diff = (sid, before, after,
                                              {a: res["advisors"][a]["AdvisorWithAtRiskStudents"] for a in res["advisors"]},
                                              {a: after_all["advisors"][a]["AdvisorWithAtRiskStudents"] for a in after_all["advisors"]})
            st.rerun()
        if st.session_state.get("last_diff") and st.session_state.last_diff[0] == sid:
            _, before, after, adv_b, adv_a = st.session_state.last_diff
            st.markdown("#### Result of the last change")
            gained = sorted(set(after["inferred_classes"]) - set(before["inferred_classes"]))
            lost = sorted(set(before["inferred_classes"]) - set(after["inferred_classes"]))
            c1, c2 = st.columns(2)
            c1.markdown("**New inferred classes**  \n" + ("  \n".join(f"➕ {x}" for x in gained) or "none"))
            c2.markdown("**Inferences withdrawn**  \n" + ("  \n".join(f"➖ {x}" for x in lost) or "none"))
            for a in adv_b:
                if adv_b[a] != adv_a.get(a):
                    st.info(f"Advisor {a}: AdvisorWithAtRiskStudents {adv_b[a]} → {adv_a[a]}")
