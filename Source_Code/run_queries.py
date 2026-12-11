"""
run_queries.py
--------------
Executes the project's DL Queries with HermiT and writes the real answers to
Ontology/DL_Queries.md and Dataset/dl_query_results.json.

Each query is written twice:
  * 'dl'   – the exact Manchester-syntax text you type into Protégé's DL Query tab
  * 'expr' – the same class expression built in Python (Owlready2)
The script adds a temporary defined class  Q_x ≡ expr  to an in-memory copy of the ontology,
runs HermiT, and reads back which individuals were classified into Q_x.
(The OWL file on disk is never modified.)

Run:   python run_queries.py
"""

import json
from owlready2 import Thing, Not
from reasoner_service import load_world, run_reasoner, ROOT

QUERIES = [
    ("Q1", "Which students are at academic risk?",
     "AcademicRisk",
     lambda o: o.AcademicRisk),
    ("Q2", "Who is eligible to register for Algorithms?",
     "isEligibleFor value Algorithms",
     lambda o: o.isEligibleFor.value(o.Algorithms)),
    ("Q3", "Which courses are recommended for Ahmed?",
     "recommendedFor value Ahmed",
     lambda o: o.recommendedFor.value(o.Ahmed)),
    ("Q4", "Which students can graduate (completed all requirements of their program)?",
     "GraduationCandidate",
     lambda o: o.GraduationCandidate),
    ("Q5", "Which courses does Programming I eventually unlock (academic pathway)?",
     "Course and requiresPriorCourse value ProgrammingI",
     lambda o: o.Course & o.requiresPriorCourse.value(o.ProgrammingI)),
    ("Q6", "Which advisors must follow up an at-risk student?",
     "AcademicAdvisor and advises some AcademicRisk",
     lambda o: o.AcademicAdvisor & o.advises.some(o.AcademicRisk)),
    ("Q7", "Which students have an outstanding failure in a core course?",
     "Student and hasFailedCourse some CoreCourse",
     lambda o: o.Student & o.hasFailedCourse.some(o.CoreCourse)),
    ("Q8", "Which students studied in the IT department (property chain)?",
     "studiedInDepartment value Dept_InformationTechnology",
     lambda o: o.studiedInDepartment.value(o.Dept_InformationTechnology)),
    ("Q9", "Which courses are gateway courses (unlock at least one other course)?",
     "GatewayCourse",
     lambda o: o.GatewayCourse),
    ("Q10", "Which CS students passed Programming I but have NOT passed Programming II? (closed records only – OWA)",
     "ComputerScienceStudent and hasPassedCourse value ProgrammingI and not (hasPassedCourse value ProgrammingII)",
     lambda o: o.ComputerScienceStudent & o.hasPassedCourse.value(o.ProgrammingI) & Not(o.hasPassedCourse.value(o.ProgrammingII))),
]


def run():
    world, onto = load_world()
    with onto:
        qclasses = {}
        for qid, _, _, build in QUERIES:
            q = type(f"Q_{qid}", (Thing,), {"namespace": onto})
            q.equivalent_to = [build(onto)]
            qclasses[qid] = q
    run_reasoner(world)
    results = []
    for qid, question, dl, _ in QUERIES:
        answer = sorted(i.name for i in qclasses[qid].instances())
        results.append({"id": qid, "question": question, "dl_query": dl, "answer": answer})
    return results


if __name__ == "__main__":
    results = run()
    (ROOT / "Dataset" / "dl_query_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    md = ["# DL Queries – Smart University Academic Advisor", "",
          "How to run in Protégé: **Reasoner → HermiT → Start reasoner**, then open "
          "**Window → Tabs → DL Query**, paste the query, tick **Instances** (and *Direct instances* OFF), "
          "click **Execute**.", "",
          "The answers below are the real HermiT results, produced by `Source_Code/run_queries.py`.", ""]
    for r in results:
        md += [f"## {r['id']}. {r['question']}", "", "```", r["dl_query"], "```", "",
               f"**Expected instances:** {', '.join(r['answer']) if r['answer'] else '(none)'}", ""]
    md += ["## Notes for the discussion", "",
           "* **Q3** uses `recommendedFor`, the inverse of `hasRecommendedCourse`. "
           "An equivalent form is `inverse (hasRecommendedCourse) value Ahmed`.",
           "* **Q5** works because `requiresPriorCourse` is **transitive** and `hasPrerequisite` is its sub-property.",
           "* **Q10** returns only students whose record is **closed** (closure axiom). Khaled also passed "
           "Programming I and is a CS student, but his record is open, so under the Open World Assumption "
           "the reasoner cannot prove he has NOT passed Programming II – he is correctly NOT returned.", ""]
    (ROOT / "Ontology" / "DL_Queries.md").write_text("\n".join(md), encoding="utf-8")

    for r in results:
        print(f"{r['id']:4} {r['dl_query']}\n     -> {r['answer']}")
