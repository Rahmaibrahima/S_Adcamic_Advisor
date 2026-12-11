"""
run_tests.py
------------
Automated test suite. Every test runs the REAL HermiT reasoner on the ontology and compares
the inferred result with the expected result.

Outputs:
    Dataset/test_results.csv            (machine-readable)
    Documentation/Test_Results.md       (table for the report / README)

Run:   python run_tests.py
"""

import csv
import datetime
from pathlib import Path

import owlready2
from reasoner_service import reason, load_world, run_reasoner, ROOT

RESULTS_CSV = ROOT / "Dataset" / "test_results.csv"
RESULTS_MD = ROOT / "Documentation" / "Test_Results.md"

base = reason()          # baseline inference (original facts)
S, C, A = base["students"], base["courses"], base["advisors"]


def fmt(x):
    if isinstance(x, (list, tuple, set)):
        return "{" + ", ".join(sorted(x)) + "}" if x else "{}"
    return str(x)


tests = []


def add(tid, kind, scenario, input_facts, expected, actual):
    tests.append({"id": tid, "type": kind, "scenario": scenario, "input": input_facts,
                  "expected": fmt(expected), "actual": fmt(actual),
                  "result": "PASS" if fmt(expected) == fmt(actual) else "FAIL"})


# ------------------------------------------------------------------ baseline inference tests
add("T01", "Consistency", "Ontology is logically consistent",
    "Full ontology (53 classes, 27 individuals)", "Consistent",
    "Inconsistent" if base["inconsistent"] else "Consistent")

add("T02", "Eligibility", "Passing Programming I qualifies Ahmed for Programming II",
    "Ahmed hasPassedCourse ProgrammingI; EligibleFor_ProgrammingII ≡ Student ⊓ hasPassedCourse value ProgrammingI",
    "Ahmed ∈ EligibleFor_ProgrammingII = True", f"Ahmed ∈ EligibleFor_ProgrammingII = {'ProgrammingII' in S['Ahmed']['eligible_for']}")

add("T03", "Eligibility (negative)", "Ali has outstanding prerequisites for Database Systems",
    "Ali passed only ProgrammingI; DatabaseSystems requires ProgrammingII",
    "Ali ∈ EligibleFor_DatabaseSystems = False", f"Ali ∈ EligibleFor_DatabaseSystems = {'DatabaseSystems' in S['Ali']['eligible_for']}")

add("T04", "Academic risk", "Failing a core course + low GPA puts Sara at risk",
    "Sara hasFailedCourse ProgrammingI (CoreCourse); studentGPA 1.8",
    {"AcademicRisk", "FailedCoreCourseStudent", "LowGPAStudent"},
    {k for k in ("AcademicRisk", "FailedCoreCourseStudent", "LowGPAStudent") if S["Sara"]["status"][k]})

add("T05", "Academic risk (negative)", "Failing an elective (non-core) course is NOT academic risk",
    "Youssef hasFailedCourse NetworkSecurity (not required by any program); GPA 2.2",
    "Youssef ∈ AcademicRisk = False", f"Youssef ∈ AcademicRisk = {S['Youssef']['status']['AcademicRisk']}")

add("T06", "Graduation", "Omar completed all 7 CS requirements",
    "Omar belongsToProgram BSc_ComputerScience + passed all 7 required courses",
    {"GraduationCandidate", "GraduationCandidate_ComputerScience"},
    {c for c in S["Omar"]["inferred_classes"] if c.startswith("GraduationCandidate")})

add("T07", "Graduation (negative)", "Mariam is missing one requirement (Algorithms)",
    "Mariam passed 6 of 7 CS required courses",
    "Mariam ∈ GraduationCandidate = False", f"Mariam ∈ GraduationCandidate = {S['Mariam']['status']['GraduationCandidate']}")

add("T08", "Graduation", "Youssef completed all IS requirements",
    "Youssef belongsToProgram BSc_InformationSystems + passed all 6 required courses",
    "Youssef ∈ GraduationCandidate = True", f"Youssef ∈ GraduationCandidate = {S['Youssef']['status']['GraduationCandidate']}")

add("T09", "Recommendation", "Recommended courses for Ahmed (eligible AND not yet passed)",
    "Ahmed passed {ProgrammingI, CalculusI, DiscreteMath}; record closed",
    {"ComputerNetworks", "ProbabilityStatistics", "ProgrammingII"}, S["Ahmed"]["recommended"])

add("T10", "Recommendation", "Sara is advised to retake Programming I",
    "Sara has not passed ProgrammingI; RecommendedFor_ProgrammingI ≡ Student ⊓ ¬(hasPassedCourse value ProgrammingI)",
    {"ProbabilityStatistics", "ProgrammingI"}, S["Sara"]["recommended"])

add("T11", "Property chain", "Nour studied in 3 departments -> MultidisciplinaryStudent",
    "Nour passed CS, IT and Math courses; studiedInDepartment ← hasPassedCourse ∘ offeredByDepartment",
    "Nour ∈ MultidisciplinaryStudent = True", f"Nour ∈ MultidisciplinaryStudent = {S['Nour']['status']['MultidisciplinaryStudent']}")

add("T12", "Cardinality", "Mariam passed ≥3 advanced courses",
    "Mariam passed ProgrammingII, DataStructures, ProbabilityStatistics (all AdvancedCourse, inferred)",
    "Mariam ∈ AdvancedStandingStudent = True", f"Mariam ∈ AdvancedStandingStudent = {S['Mariam']['status']['AdvancedStandingStudent']}")

add("T13", "Inverse property", "Advisor of an at-risk student is flagged",
    "Sara advisedBy Dr_Hassan; Sara ∈ AcademicRisk (inferred)",
    "AdvisorWithAtRiskStudents = {Dr_Hassan}", "AdvisorWithAtRiskStudents = " + fmt([a for a, v in A.items() if v["AdvisorWithAtRiskStudents"]]))

add("T14", "Transitive property", "Full prerequisite chain of Artificial Intelligence",
    "AI hasPrerequisite Algorithms; requiresPriorCourse is transitive",
    {"Algorithms", "CalculusI", "DataStructures", "DiscreteMath", "ProbabilityStatistics", "ProgrammingI", "ProgrammingII"},
    C["ArtificialIntelligence"]["all_prior_courses"])

add("T15", "Defined course class", "Which courses are NOT core (electives)",
    "CoreCourse ≡ Course ⊓ ∃isRequiredBy.AcademicProgram",
    {"ArtificialIntelligence", "NetworkSecurity"}, [c for c, v in C.items() if not v["CoreCourse"]])

add("T16", "Domain inference + OWA", "Untyped Khaled is inferred to be a Student",
    "Khaled has NO asserted class; hasPassedCourse has domain Student",
    "Khaled ∈ Student = True", f"Khaled ∈ Student = {'Khaled' in S}")

add("T17", "Open World Assumption", "Khaled's record is not closed -> no recommendation can be proven",
    "Khaled passed ProgrammingI; NO closure axiom",
    "Eligible = {CalculusI, ComputerNetworks, DiscreteMath, ProgrammingI, ProgrammingII}; Recommended = {}",
    f"Eligible = {fmt(S['Khaled']['eligible_for'])}; Recommended = {fmt(S['Khaled']['recommended'])}")

# ------------------------------------------------------------------ changed-fact tests
r = reason({"Mariam": {"passed": S["Mariam"]["passed"] + ["Algorithms"]}})
add("C01", "Changed fact", "Mariam passes Algorithms -> becomes a graduation candidate",
    "ADD Mariam hasPassedCourse Algorithms (closure updated)",
    "Before: False -> After: True",
    f"Before: {S['Mariam']['status']['GraduationCandidate']} -> After: {r['students']['Mariam']['status']['GraduationCandidate']}")

r = reason({"Sara": {"passed": ["CalculusI", "DiscreteMath", "ProgrammingI"], "failed": [], "gpa": 2.3}})
add("C02", "Changed fact", "Sara passes the Programming I retake and raises GPA to 2.3",
    "REMOVE Sara hasFailedCourse ProgrammingI; ADD hasPassedCourse ProgrammingI; GPA 1.8 -> 2.3",
    "Risk True->False; eligible by prerequisites {ComputerNetworks, ProbabilityStatistics, ProgrammingII}; Dr_Hassan flag True->False",
    f"Risk {S['Sara']['status']['AcademicRisk']}->{r['students']['Sara']['status']['AcademicRisk']}; "
    f"eligible by prerequisites {fmt(r['students']['Sara']['eligible_by_prerequisites'])}; "
    f"Dr_Hassan flag {A['Dr_Hassan']['AdvisorWithAtRiskStudents']}->{r['advisors']['Dr_Hassan']['AdvisorWithAtRiskStudents']}")

r = reason({"Ali": {"failed": ["ProgrammingII"]}})
add("C03", "Changed fact", "Ali fails Programming II (a core course)",
    "ADD Ali hasFailedCourse ProgrammingII",
    "Ali risk False->True; Dr_Laila flag False->True",
    f"Ali risk {S['Ali']['status']['AcademicRisk']}->{r['students']['Ali']['status']['AcademicRisk']}; "
    f"Dr_Laila flag {A['Dr_Laila']['AdvisorWithAtRiskStudents']}->{r['advisors']['Dr_Laila']['AdvisorWithAtRiskStudents']}")

r = reason({"Khaled": {"passed": ["ProgrammingI"], "close_record": True}})
add("C04", "Changed fact (OWA→closed)", "Closing Khaled's record lets the reasoner prove what he has NOT passed",
    "ADD closure axiom: Khaled hasPassedCourse only {ProgrammingI}",
    "Recommended {} -> {CalculusI, ComputerNetworks, DiscreteMath, ProgrammingII}",
    f"Recommended {fmt(S['Khaled']['recommended'])} -> {fmt(r['students']['Khaled']['recommended'])}")

# C05: add a passed course WITHOUT updating the closure axiom -> contradiction detected
world, onto = load_world()
onto.Ahmed.hasPassedCourse.append(onto.ProgrammingII)
try:
    run_reasoner(world)
    outcome = "Consistent"
except owlready2.OwlReadyInconsistentOntologyError:
    outcome = "Inconsistent"
add("C05", "Changed fact (consistency check)", "Adding a passed course but forgetting to update the closure axiom",
    "ADD Ahmed hasPassedCourse ProgrammingII; closure still says 'only {ProgrammingI, CalculusI, DiscreteMath}'",
    "Inconsistent", outcome)

# ------------------------------------------------------------------ write outputs
with open(RESULTS_CSV, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(tests[0].keys()))
    w.writeheader(); w.writerows(tests)

passed = sum(t["result"] == "PASS" for t in tests)
lines = [
    "# Test Results – Smart University Academic Advisor", "",
    f"Generated automatically by `Source_Code/run_tests.py` on {datetime.date.today()} "
    f"using the HermiT reasoner (via Owlready2).", "",
    f"**{passed} / {len(tests)} tests passed.**", "",
    "| ID | Type | Scenario | Input facts | Expected | Actual | Result |",
    "|---|---|---|---|---|---|---|",
]
for t in tests:
    row = [t[k].replace("|", "\\|") for k in ("id", "type", "scenario", "input", "expected", "actual", "result")]
    lines.append("| " + " | ".join(row) + " |")
RESULTS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

for t in tests:
    print(f"{t['id']}  {t['result']}  {t['scenario']}")
    if t["result"] == "FAIL":
        print(f"      expected: {t['expected']}\n      actual:   {t['actual']}")
print(f"\n{passed}/{len(tests)} passed")
