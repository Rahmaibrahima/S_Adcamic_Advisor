# Smart University Academic Advisor
**CF321 Fundamentals of AI – Project 2: Knowledge Representation and Reasoning**

A knowledge-based academic advising system. An **OWL 2 ontology** (built for **Protégé**) models students, courses, prerequisites, departments, programs and advisors. The **HermiT** reasoner then *infers* course eligibility, academic risk, graduation candidacy, course recommendations and academic pathways. An optional **Streamlit** app (creativity bonus) uses those inferred results in a visible registration workflow.

> All people, IDs and grades are fictional.

---

## 1. Folder structure

```
Smart_Academic_Advisor/
├── README.md                     ← you are here
├── Ontology/
│   ├── smart_academic_advisor.owl   ← THE ontology (open in Protégé)
│   ├── DL_Queries.md                ← 10 DL queries + verified answers
│   └── Demo_Playbook.md             ← step-by-step live demo script
├── Source_Code/
│   ├── build_ontology.py         ← regenerates the .owl from sample data
│   ├── reasoner_service.py       ← loads OWL, runs HermiT, reads inferences
│   ├── run_tests.py              ← 22 automated test cases
│   ├── run_queries.py            ← runs the 10 DL queries with HermiT
│   ├── export_results.py         ← exports inferred results to JSON
│   ├── make_diagrams.py          ← regenerates the diagrams (needs Graphviz)
│   ├── app.py                    ← Streamlit application (bonus)
│   ├── requirements.txt
│   └── .streamlit/config.toml
├── Dataset/
│   ├── sample_data.json          ← fictional input data
│   ├── inferred_results.json     ← reasoner output (export)
│   ├── dl_query_results.json     ← query answers
│   └── test_results.csv          ← test input / expected / actual
├── Documentation/                ← technical report (.docx + .md), test results, app screenshots
├── Discussion_Guide/             ← viva study guide (.docx + .md)
├── Diagrams/                     ← architecture, class hierarchy, properties, pathway, flows (.png + .dot)
└── Presentation/                 ← discussion slides (.pptx)
```

---

## 2. Part A: Protégé only (the required project)

1. Install **Protégé 5.6.x Desktop**: https://protege.stanford.edu (Windows bundle; Java is included).
2. **File → Open…** → `Ontology/smart_academic_advisor.owl`.
3. **Reasoner → HermiT**, then **Reasoner → Start reasoner**.
4. **Entities → Individuals**: select a student (e.g. *Sara*). Inferred types appear in **yellow**. Click **?** next to one to see the explanation.
5. **Window → Tabs → DL Query**: paste a query from `Ontology/DL_Queries.md`, tick **Instances**, click **Execute**.
6. Changed-fact demo: follow `Ontology/Demo_Playbook.md` (Demo A is a single edit).

### What the reasoner infers

| Module | Defined class / property | Example result |
|---|---|---|
| Course eligibility | `EligibleFor_<Course>` ≡ Student ⊓ hasPassedCourse value each prerequisite → `isEligibleFor` | Ahmed is eligible for Programming II |
| Academic risk | `AcademicRisk` ≡ LowGPAStudent ⊔ FailedCoreCourseStudent | Sara is at risk; Youssef (failed an *elective*) is not |
| Graduation progress | `GraduationCandidate_<Program>` ≡ program ⊓ passed every required course | Omar and Youssef can graduate; Mariam cannot (missing Algorithms) |
| Recommendations | `RecommendedFor_<Course>` ≡ eligible ⊓ ¬ passed → `hasRecommendedCourse` | Ahmed: ProgrammingII, ComputerNetworks, ProbabilityStatistics |
| Academic pathway | transitive `requiresPriorCourse`, inverse `unlocksCourse`, `GatewayCourse`, `AdvancedCourse`, `CoreCourse` | Programming I eventually unlocks 8 courses |
| Advisor alerts | `AdvisorWithAtRiskStudents` ≡ AcademicAdvisor ⊓ ∃advises.AcademicRisk | Dr_Hassan is flagged (via Sara) |

### Ontology size
53 classes (37 of them defined with ≡ rules) · 17 object properties · 7 data properties · 27 individuals (8 students, 12 courses, 3 departments, 2 programs, 2 advisors).

---

## 3. Part B: Python tools and app (Windows)

### Prerequisites
* **Python 3.10 or newer**: https://www.python.org/downloads/ (tick *Add python.exe to PATH*).
* **Java**, needed by the HermiT reasoner. Pick one:
  * install **Eclipse Temurin 17**: https://adoptium.net (tick *Set JAVA_HOME* / *Add to PATH*), **or**
  * reuse Protégé's bundled Java. The app searches `C:\Program Files\Protege*`, `Downloads`, `Desktop` and your home folder automatically. Otherwise set it yourself:
    `set JAVA_EXE=C:\path\to\Protege-5.6.x\jre\bin\java.exe`

### Install (Command Prompt)
```bat
cd path\to\Smart_Academic_Advisor\Source_Code
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Run
```bat
python run_tests.py          :: runs the 22 tests with HermiT -> Documentation\Test_Results.md
python run_queries.py        :: runs the 10 DL queries        -> Ontology\DL_Queries.md
python export_results.py     :: exports inferences            -> Dataset\inferred_results.json
streamlit run app.py         :: opens the app at http://localhost:8501
```
Optional: `python build_ontology.py` regenerates the .owl from `Dataset/sample_data.json`. `python make_diagrams.py` regenerates the diagrams (requires Graphviz).

**Without Java**, the app still opens: it shows the results previously exported by `export_results.py` (a sidebar banner says so). Live what-if reasoning needs Java.

### App screens
Overview (inferred status + the rules that fired) · Eligibility & recommendations · **Registration request** (approved/rejected strictly from the inferred `isEligibleFor`) · Graduation progress · Academic pathway graph · Advisor dashboard · **What-if** (change a fact → HermiT re-runs → shows gained and withdrawn inferences).

**Design rule:** the app never computes eligibility, risk, graduation or recommendations itself. It only displays what HermiT inferred and explains which axiom produced it.

---

## 4. Testing summary
`run_tests.py` covers 22 cases (17 inference tests + 5 changed-fact tests), each with input, expected and actual result: **22/22 pass**. See `Documentation/Test_Results.md`.

The changed-fact cases:
* C01: Mariam passes Algorithms → becomes GraduationCandidate
* C02: Sara passes her retake and her GPA rises to 2.3 → leaves AcademicRisk; Dr_Hassan is no longer flagged
* C03: Ali fails Programming II → becomes AcademicRisk; Dr_Laila is flagged
* C04: Khaled's record is closed → recommendations appear (Open World Assumption)
* C05: a passed course is added without updating the closure axiom → the reasoner reports an inconsistency

---

## 5. Key modelling decisions (short)
* **Defined classes (≡)** carry the rules, so conclusions are *inferred*, never typed in by hand.
* **Closure axioms** (`hasPassedCourse only {…}`) let the reasoner prove what a student has *not* passed. OWL is open-world, so without them recommendations cannot be inferred (see Khaled).
* **AllDifferent** on courses, departments and programs: OWL has no Unique Name Assumption.
* `studiedInDepartment` is a **property chain**. OWL 2 DL forbids cardinality restrictions on it, so `MultidisciplinaryStudent` uses one `value` restriction per department instead.
* `hasFailedCourse` means an **outstanding** failure. When a student passes the retake, the fact moves to `hasPassedCourse`.

## 6. Tools
Protégé 5.6 · HermiT (bundled with Protégé and with Owlready2) · OWL 2 DL · Python 3.10+ · Owlready2 · Streamlit · Graphviz (diagrams only)
