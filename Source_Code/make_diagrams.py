"""
make_diagrams.py – regenerates every diagram in Diagrams/ (requires Graphviz 'dot' on PATH).
The course pathway is read from the reasoner's exported results, so it always matches the ontology.
Run:   python make_diagrams.py
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Diagrams"
F = 'fontname="Helvetica"'
NAVY, BLUE, GREEN, RED, AMBER, GREY = "#1b3a6b", "#dde9fb", "#dcf5e3", "#fde2e1", "#fff1d6", "#eceff3"

diagrams = {}

diagrams["01_system_architecture"] = f'''
digraph G {{ rankdir=TB; graph [{F} fontsize=13 pad=0.3 nodesep=0.4 ranksep=0.6];
 node [{F} shape=box style="rounded,filled" fontsize=11]; edge [{F} fontsize=9 color="#555555"];
 subgraph cluster_k {{ label="Knowledge layer"; style="rounded,dashed"; color="#8899aa";
   data [label="sample_data.json\\n(fictional students,\\ncourses, programs)" fillcolor="{GREY}"];
   build [label="build_ontology.py" fillcolor="{AMBER}"];
   owl [label="smart_academic_advisor.owl\\nOWL 2 ontology\\nTBox + ABox" fillcolor="{BLUE}" penwidth=2]; }}
 subgraph cluster_r {{ label="Reasoning layer"; style="rounded,dashed"; color="#8899aa";
   prot [label="Protégé 5.x\\n(edit, DL Query)" fillcolor="{GREEN}"];
   hermit [label="HermiT OWL reasoner\\nconsistency + classification\\n+ property inference" fillcolor="{RED}" penwidth=2];
   rs [label="reasoner_service.py\\n(Owlready2 bridge)" fillcolor="{AMBER}"]; }}
 subgraph cluster_a {{ label="Application & evaluation layer"; style="rounded,dashed"; color="#8899aa";
   app [label="Streamlit app (app.py)\\nadvisor UI + registration\\n+ what-if" fillcolor="{GREEN}"];
   tests [label="run_tests.py\\n22 test cases" fillcolor="{GREY}"];
   q [label="run_queries.py\\n10 DL queries" fillcolor="{GREY}"];
   exp [label="export_results.py\\ninferred_results.json" fillcolor="{GREY}"]; }}
 data -> build -> owl;
 owl -> prot [label="open"]; prot -> hermit [label="Start reasoner"];
 owl -> rs [label="load"]; rs -> hermit [label="sync_reasoner()"]; hermit -> rs [label="inferred facts"];
 rs -> app; rs -> tests; rs -> q; rs -> exp; exp -> app [style=dashed label="offline fallback"];
}}'''

_DEF = "AdvisorWithAtRiskStudents AdvancedCourse GatewayCourse CoreCourse AcademicRisk GoodStanding HonorsStudent LowGPAStudent FailedCoreCourseStudent ComputerScienceStudent InformationSystemsStudent GraduationCandidate GraduationCandidate_ComputerScience GraduationCandidate_InformationSystems AdvancedStandingStudent MultidisciplinaryStudent elig rec".split()
DEFINED = " ".join(f'{n} [fillcolor="{BLUE}"];' for n in _DEF)
diagrams["02_class_hierarchy"] = f'''
digraph G {{ rankdir=LR; graph [{F} fontsize=12 pad=0.3 nodesep=0.12 ranksep=0.5];
 node [{F} shape=box style="rounded,filled" fontsize=10 fillcolor="{GREY}"]; edge [arrowhead=empty color="#666666"];
 Thing [fillcolor="white"];
 Thing -> {{Person Course Department AcademicProgram}};
 Person -> {{Student AcademicAdvisor}};
 AcademicAdvisor -> AdvisorWithAtRiskStudents;
 Course -> {{ProgrammingCourse NetworkingCourse DatabaseCourse MathematicsCourse AICourse AdvancedCourse GatewayCourse CoreCourse}};
 Student -> {{StandingCategory ProgramCategory ProgressCategory EligibilityCategory RecommendationCategory}};
 StandingCategory -> {{AcademicRisk GoodStanding HonorsStudent LowGPAStudent FailedCoreCourseStudent}};
 ProgramCategory -> {{ComputerScienceStudent InformationSystemsStudent}};
 ProgressCategory -> {{GraduationCandidate GraduationCandidate_ComputerScience GraduationCandidate_InformationSystems AdvancedStandingStudent MultidisciplinaryStudent}};
 EligibilityCategory -> elig; RecommendationCategory -> rec;
 elig [label="EligibleFor_<Course>\\n(9 classes)"]; rec [label="RecommendedFor_<Course>\\n(12 classes)"];
 {DEFINED}
 legend [shape=plaintext fillcolor="white" style="" label=<<table border="0" cellborder="1" cellspacing="0" cellpadding="4">
   <tr><td bgcolor="{GREY}">Primitive (asserted) class</td></tr><tr><td bgcolor="{BLUE}">Defined class (≡) – filled by the reasoner</td></tr></table>>];
}}'''

diagrams["03_properties"] = f'''
digraph G {{ rankdir=TB; graph [{F} fontsize=12 pad=0.3 nodesep=0.6 ranksep=1.1];
 node [{F} shape=box style="rounded,filled" fontsize=11]; edge [{F} fontsize=9];
 Student [fillcolor="{BLUE}"]; Course [fillcolor="{GREEN}"]; Department [fillcolor="{AMBER}"];
 AcademicProgram [fillcolor="{AMBER}"]; AcademicAdvisor [fillcolor="{BLUE}"];
 Student -> Course [label="hasPassedCourse\\nhasFailedCourse"];
 Student -> Course [label="isEligibleFor (inferred)\\nhasRecommendedCourse (inferred)" color="#c0392b" fontcolor="#c0392b" style=dashed];
 Course -> Course [label="hasPrerequisite ⊑ requiresPriorCourse (transitive)\\ninverses: isPrerequisiteOf, unlocksCourse"];
 Student -> AcademicProgram [label="belongsToProgram (functional)"];
 AcademicProgram -> Course [label="requiresCourse\\n(inverse: isRequiredBy)"];
 Course -> Department [label="offeredByDepartment (functional)"];
 AcademicProgram -> Department [label="programOfDepartment"];
 Student -> AcademicAdvisor [label="advisedBy (functional)\\n(inverse: advises)"];
 Student -> Department [label="studiedInDepartment =\\nhasPassedCourse ∘ offeredByDepartment\\n(property chain, inferred)" color="#c0392b" fontcolor="#c0392b" style=dashed];
 dp [shape=note fillcolor="white" label="Data properties\\nstudentName, studentID, studentGPA (decimal)\\ncourseCode, courseTitle, creditHours, courseSemester"];
}}'''

diagrams["05_reasoning_flow"] = f'''
digraph G {{ rankdir=LR; graph [{F} fontsize=12 pad=0.3 ranksep=0.5]; node [{F} shape=box style="rounded,filled" fontsize=11]; edge [color="#555555"];
 a [label="1. Asserted facts (ABox)\\nAli hasPassedCourse ProgrammingI\\nAli advisedBy Dr_Laila" fillcolor="{GREY}"];
 b [label="2. Logical axioms (TBox)\\nEligibleFor_X ≡ Student ⊓ hasPassedCourse value P…\\nAcademicRisk ≡ LowGPA ⊔ FailedCore" fillcolor="{AMBER}"];
 c [label="3. HermiT\\nconsistency check\\nclassification\\nrealisation" fillcolor="{RED}" penwidth=2];
 d [label="4. Inferred knowledge\\nAli ∈ EligibleFor_ProgrammingII\\nAli isEligibleFor ProgrammingII" fillcolor="{BLUE}"];
 e [label="5. Use\\nDL Query in Protégé\\nStreamlit app decisions\\nautomated tests" fillcolor="{GREEN}"];
 a -> c; b -> c; c -> d -> e;
}}'''

diagrams["06_inference_chain_demo"] = f'''
digraph G {{ rankdir=TB; graph [{F} fontsize=12 pad=0.3 nodesep=0.4]; node [{F} shape=box style="rounded,filled" fontsize=10.5]; edge [{F} fontsize=9];
 f1 [label="NEW FACT\\nAli hasFailedCourse ProgrammingII" fillcolor="{AMBER}" penwidth=2];
 f2 [label="Asserted\\nBSc_InformationSystems requiresCourse ProgrammingII" fillcolor="{GREY}"];
 f3 [label="Asserted\\nAli advisedBy Dr_Laila" fillcolor="{GREY}"];
 i1 [label="Inferred: ProgrammingII ∈ CoreCourse\\n(CoreCourse ≡ Course ⊓ ∃isRequiredBy.AcademicProgram)" fillcolor="{BLUE}"];
 i2 [label="Inferred: Ali ∈ FailedCoreCourseStudent\\n(≡ Student ⊓ ∃hasFailedCourse.CoreCourse)" fillcolor="{BLUE}"];
 i3 [label="Inferred: Ali ∈ AcademicRisk\\n(≡ LowGPAStudent ⊔ FailedCoreCourseStudent)" fillcolor="{RED}"];
 i4 [label="Inferred: Dr_Laila advises Ali  (inverse property)" fillcolor="{BLUE}"];
 i5 [label="Inferred: Dr_Laila ∈ AdvisorWithAtRiskStudents\\n(≡ AcademicAdvisor ⊓ ∃advises.AcademicRisk)" fillcolor="{RED}"];
 f2 -> i1; f1 -> i2; i1 -> i2; i2 -> i3; f3 -> i4; i3 -> i5; i4 -> i5;
}}'''

diagrams["07_app_registration_workflow"] = f'''
digraph G {{ rankdir=LR; graph [{F} fontsize=12 pad=0.3]; node [{F} shape=box style="rounded,filled" fontsize=11]; edge [{F} fontsize=9];
 s [label="Student selects\\ncourse in app" fillcolor="{GREY}"];
 r [label="reasoner_service.reason()\\nHermiT run" fillcolor="{RED}"];
 d [label="Is  isEligibleFor(student, course)\\ninferred?" shape=diamond fillcolor="{AMBER}"];
 y [label="APPROVED\\nshow rule that fired\\nadd to registrations" fillcolor="{GREEN}"];
 n [label="REJECTED\\nlist missing prerequisites" fillcolor="{RED}"];
 s -> r -> d; d -> y [label="yes"]; d -> n [label="no"];
}}'''


def course_pathway():
    res = json.loads((ROOT / "Dataset" / "inferred_results.json").read_text(encoding="utf-8"))
    col = {"Dept_ComputerScience": BLUE, "Dept_InformationTechnology": GREEN, "Dept_Mathematics": AMBER}
    lines = [f'digraph G {{ rankdir=LR; graph [{F} pad=0.3 nodesep=0.3 ranksep=0.7]; '
             f'node [{F} shape=box style="rounded,filled" fontsize=10.5]; edge [color="#555555"];']
    for c, v in res["courses"].items():
        extra = ' penwidth=2.2' if v["CoreCourse"] else ' style="rounded,filled,dashed"'
        lines.append(f'"{c}" [label="{v["code"]}\\n{v["title"]}" fillcolor="{col[v["department"]]}"{extra}];')
    for c, v in res["courses"].items():
        for p in v["direct_prerequisites"]:
            lines.append(f'"{p}" -> "{c}";')
    lines.append(f'legend [shape=plaintext style="" label=<<table border="0" cellborder="1" cellspacing="0" cellpadding="4">'
                 f'<tr><td bgcolor="{BLUE}">Computer Science dept</td><td bgcolor="{GREEN}">IT dept</td>'
                 f'<td bgcolor="{AMBER}">Mathematics dept</td></tr><tr><td colspan="3">Bold border = CoreCourse (inferred) · '
                 f'Dashed = elective · Arrow = hasPrerequisite</td></tr></table>>];')
    lines.append("}")
    return "\n".join(lines)


diagrams["04_course_pathway"] = course_pathway()

if __name__ == "__main__":
    for name, dot in diagrams.items():
        (OUT / f"{name}.dot").write_text(dot, encoding="utf-8")
        subprocess.run(["dot", "-Tpng", "-Gdpi=170", str(OUT / f"{name}.dot"), "-o", str(OUT / f"{name}.png")], check=True)
        print("wrote", name)
