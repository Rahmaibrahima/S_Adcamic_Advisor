---
title: "Smart University Academic Advisor"
subtitle: "Technical Report – CF321 Fundamentals of AI, Project 2: Knowledge Representation and Reasoning"
date: "December 2026"
---

# 1. Introduction and Problem Statement

Students often struggle to answer simple but important questions about their own studies. Which courses can I register for next semester? Am I at academic risk? What is still missing before I can graduate? Which course opens the most doors for me? A human academic advisor answers these by applying university rules to the student's record: prerequisites, program requirements and GPA thresholds.

This project builds a **knowledge-based system** that acts like a basic academic advisor. Instead of hard-coding the rules in a programming language, the domain knowledge is represented in an **OWL 2 ontology** and the conclusions are **derived automatically by a logical reasoner (HermiT)**.

**Intended user:** students and academic advisors in a (fictional) Faculty of Computers and Information Technology.

**Questions the system answers**

1. Which courses is a student eligible to register for?
2. Which students are at academic risk, and which advisors must follow up?
3. Has a student completed all graduation requirements of their program?
4. Which courses should a student take next (eligible and not yet passed)?
5. How are courses connected, and which courses unlock more advanced ones?

# 2. Project Objectives

* Model a realistic university advising domain as an OWL ontology in Protégé (classes, object and data properties, individuals).
* Express every advising rule as a **logical definition** (equivalent classes, restrictions, property characteristics) instead of writing conclusions by hand.
* Use the HermiT reasoner to check **consistency** and to **infer** new facts.
* Answer the five questions with **DL Queries**.
* Test the system with representative cases, including cases where **changing one fact changes the conclusion**.
* (Creativity bonus) Build an application that uses the reasoner's results in a visible workflow: course registration approval.

# 3. Proposed Solution

The solution has five connected capabilities, all driven by the same ontology:

| Module | What it does | Main OWL technique |
|---|---|---|
| Course Eligibility Checker | Infers which courses a student may register for | Equivalent class = intersection of `hasValue` restrictions; subclass axiom that implies `isEligibleFor` |
| Academic Risk Detection | Flags students with a low GPA or an outstanding failure in a core course; flags their advisor | Data-range restriction (`decimal[< 2.0]`), union, existential restriction, inverse property |
| Graduation Progress | Infers whether a student passed every required course of their program | Intersection of `hasValue` restrictions per program |
| Course Recommendations | Recommends courses the student is eligible for and has not yet passed | Negation (`not`) + closure axioms |
| Academic Pathway | Shows prerequisite chains and the courses each course unlocks | Transitive property, inverse properties, defined classes `AdvancedCourse`, `GatewayCourse`, `CoreCourse` |

# 4. System Architecture

![System architecture](../Diagrams/01_system_architecture.png){width=52%}

The system has three layers:

1. **Knowledge layer.** `sample_data.json` holds the fictional facts. `build_ontology.py` turns them, together with all logical axioms, into `smart_academic_advisor.owl`. The OWL file is the single source of truth and can be opened and edited directly in Protégé.
2. **Reasoning layer.** HermiT reads the ontology, checks consistency, classifies the class hierarchy and *realises* individuals (finds every class each individual belongs to). In Protégé this is **Reasoner → Start reasoner**. From Python, `reasoner_service.py` calls the same HermiT through Owlready2.
3. **Application and evaluation layer.** The tests, the DL queries, the JSON export and the Streamlit app all consume the inferred results through `reasoner_service.py`. None of them re-implements the rules.

![Reasoning flow](../Diagrams/05_reasoning_flow.png)

# 5. AI Concepts Used

## 5.1 Knowledge Representation with ontologies
An ontology is a formal, explicit description of a domain: the kinds of things (classes), how they relate (properties) and the concrete objects (individuals). OWL 2 DL is based on **Description Logic (SROIQ(D))**, a decidable fragment of first-order logic, so a reasoner is guaranteed to finish and give correct answers.

* **TBox** (terminology): classes, properties and axioms, e.g. `AcademicRisk ≡ LowGPAStudent ⊔ FailedCoreCourseStudent`.
* **ABox** (assertions): facts about individuals, e.g. `Sara hasFailedCourse ProgrammingI`.

## 5.2 Automated reasoning
HermiT uses a **hypertableau** algorithm. It performs:

* **Consistency checking**: is there any contradiction? (test T01, demo C05)
* **Classification**: computes the full class hierarchy, including subclass links nobody wrote. Example: HermiT infers `GraduationCandidate ⊑ AdvancedStandingStudent`, because every graduate in both programs must have passed at least three courses with prerequisites.
* **Realisation**: finds every class each individual belongs to, e.g. `Sara ∈ AcademicRisk`.
* **Property inference**: derives property values through sub-properties, inverses, transitivity and property chains, e.g. `Dr_Laila advises Ali`, `ArtificialIntelligence requiresPriorCourse ProgrammingI`.

## 5.3 Necessary and sufficient conditions
A **primitive class** (`SubClassOf`) states only necessary conditions: every member has the property, but having the property does not make you a member. A **defined class** (`EquivalentTo`) states necessary *and sufficient* conditions, so the reasoner can classify any individual that satisfies them. All 37 rule classes in this project are defined classes.

## 5.4 Open World Assumption (OWA)
OWL assumes the world is open: if a fact is not stated, it is **unknown**, not false. That matters for recommendations, which need "has *not* passed X". The project handles it with **closure axioms** (`hasPassedCourse only {list}`) plus `AllDifferent`. Khaled, a student without a closure axiom, shows the effect: he is eligible for courses, but the reasoner refuses to recommend any (tests T17, C04).

## 5.5 No Unique Name Assumption
OWL does not assume that two different names mean two different things. Without `AllDifferent`, HermiT could not count distinct courses (cardinality) or prove that ProgrammingII is not one of Ahmed's listed courses.

# 6. Ontology Design

## 6.1 Class hierarchy

![Class hierarchy (grey = asserted, blue = defined)](../Diagrams/02_class_hierarchy.png)

| Main class | Subclasses | Notes |
|---|---|---|
| Person | Student, AcademicAdvisor | Disjoint siblings |
| Course | ProgrammingCourse, NetworkingCourse, DatabaseCourse, MathematicsCourse, AICourse | Disjoint; plus defined AdvancedCourse, GatewayCourse, CoreCourse |
| Department | individuals: Dept_ComputerScience, Dept_InformationTechnology, Dept_Mathematics | |
| AcademicProgram | individuals: BSc_ComputerScience, BSc_InformationSystems | |
| Student → categories | StandingCategory, ProgramCategory, ProgressCategory, EligibilityCategory, RecommendationCategory | Organisational parents for the defined student classes |

`Person`, `Course`, `Department` and `AcademicProgram` are declared **disjoint**, so an individual typed as both a Student and a Course makes the ontology inconsistent.

## 6.2 Properties

![Object and data properties](../Diagrams/03_properties.png){width=100%}

| Object property | Domain → Range | Characteristics |
|---|---|---|
| hasPassedCourse | Student → Course | used in a property chain |
| hasFailedCourse | Student → Course | outstanding failure |
| hasPrerequisite | Course → Course | sub-property of requiresPriorCourse; inverse isPrerequisiteOf |
| requiresPriorCourse | Course → Course | **transitive**; inverse unlocksCourse |
| belongsToProgram | Student → AcademicProgram | functional |
| requiresCourse | AcademicProgram → Course | inverse isRequiredBy |
| offeredByDepartment | Course → Department | functional |
| programOfDepartment | AcademicProgram → Department | |
| advisedBy | Student → AcademicAdvisor | functional; inverse advises |
| studiedInDepartment | Student → Department | **property chain** hasPassedCourse ∘ offeredByDepartment |
| isEligibleFor | Student → Course | inferred |
| hasRecommendedCourse | Student → Course | inferred; inverse recommendedFor |

Data properties: `studentName`, `studentID`, `studentGPA` (xsd:decimal), `courseCode`, `courseTitle`, `creditHours`, `courseSemester`.

## 6.3 Logical definitions (the rules)

| # | Axiom (Manchester / DL notation) | Purpose |
|---|---|---|
| 1 | `EligibleFor_DataStructures ≡ Student ⊓ hasPassedCourse value ProgrammingII ⊓ hasPassedCourse value DiscreteMath` and `EligibleFor_DataStructures ⊑ isEligibleFor value DataStructures` | Eligibility (one class per course with prerequisites; 9 classes) |
| 2 | `Student ⊑ isEligibleFor value ProgrammingI` (likewise CalculusI, DiscreteMath) | Every student may take entry courses |
| 3 | `RecommendedFor_X ≡ EligibleFor_X ⊓ ¬(hasPassedCourse value X)` and `⊑ hasRecommendedCourse value X` | Recommendation (12 classes) |
| 4 | `LowGPAStudent ≡ Student ⊓ studentGPA some decimal[< 2.0]` | GPA threshold |
| 5 | `CoreCourse ≡ Course ⊓ ∃isRequiredBy.AcademicProgram` | Core vs elective (inferred) |
| 6 | `FailedCoreCourseStudent ≡ Student ⊓ ∃hasFailedCourse.CoreCourse` | Failure in a core course |
| 7 | `AcademicRisk ≡ LowGPAStudent ⊔ FailedCoreCourseStudent` | Risk detection |
| 8 | `GoodStanding ≡ Student ⊓ studentGPA some decimal[≥ 2.0]`; `HonorsStudent ≡ … ≥ 3.5` | Standing |
| 9 | `AdvisorWithAtRiskStudents ≡ AcademicAdvisor ⊓ ∃advises.AcademicRisk` | Advisor alert via inverse |
| 10 | `GraduationCandidate_ComputerScience ≡ Student ⊓ belongsToProgram value BSc_ComputerScience ⊓ hasPassedCourse value ProgrammingI ⊓ … (7 courses)` | Graduation |
| 11 | `GraduationCandidate ≡ GraduationCandidate_ComputerScience ⊔ GraduationCandidate_InformationSystems` | Graduation (any program) |
| 12 | `AdvancedCourse ≡ Course ⊓ ∃hasPrerequisite.Course`; `GatewayCourse ≡ Course ⊓ ∃isPrerequisiteOf.Course` | Pathway |
| 13 | `AdvancedStandingStudent ≡ Student ⊓ ≥3 hasPassedCourse.AdvancedCourse` | Qualified cardinality |
| 14 | `MultidisciplinaryStudent ≡ Student ⊓ studiedInDepartment value Dept_ComputerScience ⊓ … value Dept_InformationTechnology ⊓ … value Dept_Mathematics` | Property chain |
| 15 | `ComputerScienceStudent ≡ Student ⊓ belongsToProgram value BSc_ComputerScience` | Program association |
| 16 | Closure: `Ahmed: hasPassedCourse only {ProgrammingI, CalculusI, DiscreteMath}` | Makes negation provable (OWA) |
| 17 | `AllDifferent(courses)`, `AllDifferent(departments)`, `AllDifferent(programs)` | No Unique Name Assumption |

# 7. Dataset

There is no external dataset: the knowledge base is **fictional sample data** (allowed by the brief), stored in `Dataset/sample_data.json` and converted to OWL individuals.

![Course catalogue and prerequisite pathway](../Diagrams/04_course_pathway.png)

* **12 courses** across 3 departments, each with code, title, credit hours, recommended semester, type, department and prerequisites.
* **2 programs**: B.Sc. Computer Science (7 required courses) and B.Sc. Information Systems (6 required courses).
* **8 students**, each designed to exercise a different rule:

| Student | Program | GPA | Designed to show |
|---|---|---|---|
| Ahmed | CS | 3.1 | Normal progress; basic eligibility and recommendations |
| Sara | CS | 1.8 | Failed a core course + low GPA → AcademicRisk; retake recommended |
| Omar | CS | 3.7 | All CS requirements → GraduationCandidate, Honors, AdvancedStanding |
| Mariam | CS | 3.3 | Missing one requirement (Algorithms) → not a graduate yet |
| Ali | IS | 2.4 | Outstanding prerequisites → not eligible for most courses |
| Nour | IS | 2.9 | Courses in 3 departments → MultidisciplinaryStudent (property chain) |
| Youssef | IS | 2.2 | Graduate who failed an *elective* → correctly NOT at risk |
| Khaled | CS | – | No asserted class, open record → domain inference + OWA |

**Preprocessing:** `build_ontology.py` resolves every reference by name (a missing prerequisite, required course or advisor stops the build with an error), creates the individuals, adds closure axioms for students whose record is complete, and declares `AllDifferent`.

# 8. Technologies

| Technology | Role | Why |
|---|---|---|
| OWL 2 DL | Knowledge representation language | W3C standard; decidable; required by the brief |
| Protégé 5.6 | Ontology editor, reasoner front-end, DL Query | Required by the brief; industry-standard |
| HermiT | OWL 2 DL reasoner | Complete for OWL 2 DL, supports data ranges, chains, cardinality and nominals; bundled with Protégé |
| Python 3.10+ | Automation, tests, app | Readable; strong ontology library |
| Owlready2 | Loads OWL in Python and calls HermiT | Ships HermiT; lets the app use real inferences |
| Streamlit | Web interface | A full UI in pure Python; quick to demo |
| Graphviz | Diagrams and pathway graph | Generates the diagrams from code, so they match the ontology |

# 9. Database

The project does **not** use a relational database. The ontology *is* the knowledge base: OWL individuals and property assertions play the role of table rows and foreign keys, and the reasoner adds logical inference that SQL does not provide. For comparison, a `Student` row with an `advisor_id` foreign key corresponds to the OWL assertion `Sara advisedBy Dr_Hassan`.

# 10. Important Code Sections

**`build_ontology.py`** defines the classes, properties and axioms with Owlready2. Excerpt (eligibility rule):

```python
cond = Student
for p in c["prerequisites"]:
    cond = cond & hasPassedCourse.value(courses[p])      # AND of hasValue restrictions
ec = type(f"EligibleFor_{cname}", (EligibilityCategory,), {"namespace": onto})
ec.equivalent_to = [cond]                                  # necessary + sufficient
ec.is_a.append(isEligibleFor.value(courses[cname]))        # members get the property
```

**`reasoner_service.py`** is the bridge: `load_world()` loads the OWL file into an isolated World; `apply_changes()` applies what-if facts and regenerates the closure axiom; `run_reasoner()` calls `sync_reasoner(infer_property_values=True)` (HermiT); `extract_results()` **reads** the inferred classes and properties. It contains no advising logic.

**`run_tests.py`** builds 22 test cases with input, expected and actual results, and writes `test_results.csv` and `Test_Results.md`.

**`run_queries.py`** adds each DL query as a temporary defined class, runs HermiT and reports its instances. These are the answers Protégé's DL Query tab returns.

**`app.py`** is the Streamlit UI. The registration step approves a request only if the inferred `isEligibleFor(student, course)` exists:

```python
eligible = req in S["isEligibleFor_property"]   # decision = reasoner output only
```

# 11. Implementation Steps

1. Defined the problem, users and questions (Section 1).
2. Designed the class hierarchy and properties; added disjointness and property characteristics.
3. Wrote the fictional catalogue, programs and student records.
4. Wrote the defined classes for each module; added closure axioms and `AllDifferent`.
5. Ran HermiT. The first run exposed an **OWL 2 DL violation**: a cardinality restriction (`min 3`) on the property-chain property `studiedInDepartment`, which is non-simple. The rule was redesigned with `value` restrictions.
6. Verified the inferences and wrote 22 automated tests and 10 DL queries.
7. Added the general axiom for entry-level courses so that every registration decision in the app is a reasoner fact.
8. Built the Streamlit app, diagrams and documentation.

# 12. Testing and Results

All tests run the real HermiT reasoner. **Result: 22 / 22 passed.** The full table, with input facts, is in `Documentation/Test_Results.md` and `Dataset/test_results.csv`.

| ID | Scenario | Expected | Actual | Result |
|---|---|---|---|---|
| T01 | Ontology is logically consistent | Consistent | Consistent | PASS |
| T02 | Passing Programming I qualifies Ahmed for Programming II | Ahmed ∈ EligibleFor_ProgrammingII = True | Ahmed ∈ EligibleFor_ProgrammingII = True | PASS |
| T03 | Ali has outstanding prerequisites for Database Systems | Ali ∈ EligibleFor_DatabaseSystems = False | Ali ∈ EligibleFor_DatabaseSystems = False | PASS |
| T04 | Failing a core course + low GPA puts Sara at risk | {AcademicRisk, FailedCoreCourseStudent, LowGPAStudent} | {AcademicRisk, FailedCoreCourseStudent, LowGPAStudent} | PASS |
| T05 | Failing an elective (non-core) course is NOT academic risk | Youssef ∈ AcademicRisk = False | Youssef ∈ AcademicRisk = False | PASS |
| T06 | Omar completed all 7 CS requirements | {GraduationCandidate, GraduationCandidate_ComputerScience} | {GraduationCandidate, GraduationCandidate_ComputerScience} | PASS |
| T07 | Mariam is missing one requirement (Algorithms) | Mariam ∈ GraduationCandidate = False | Mariam ∈ GraduationCandidate = False | PASS |
| T08 | Youssef completed all IS requirements | Youssef ∈ GraduationCandidate = True | Youssef ∈ GraduationCandidate = True | PASS |
| T09 | Recommended courses for Ahmed (eligible AND not yet passed) | {ComputerNetworks, ProbabilityStatistics, ProgrammingII} | {ComputerNetworks, ProbabilityStatistics, ProgrammingII} | PASS |
| T10 | Sara is advised to retake Programming I | {ProbabilityStatistics, ProgrammingI} | {ProbabilityStatistics, ProgrammingI} | PASS |
| T11 | Nour studied in 3 departments -> MultidisciplinaryStudent | Nour ∈ MultidisciplinaryStudent = True | Nour ∈ MultidisciplinaryStudent = True | PASS |
| T12 | Mariam passed ≥3 advanced courses | Mariam ∈ AdvancedStandingStudent = True | Mariam ∈ AdvancedStandingStudent = True | PASS |
| T13 | Advisor of an at-risk student is flagged | AdvisorWithAtRiskStudents = {Dr_Hassan} | AdvisorWithAtRiskStudents = {Dr_Hassan} | PASS |
| T14 | Full prerequisite chain of Artificial Intelligence | {Algorithms, CalculusI, DataStructures, DiscreteMath, ProbabilityStatistics, ProgrammingI, ProgrammingII} | {Algorithms, CalculusI, DataStructures, DiscreteMath, ProbabilityStatistics, ProgrammingI, ProgrammingII} | PASS |
| T15 | Which courses are NOT core (electives) | {ArtificialIntelligence, NetworkSecurity} | {ArtificialIntelligence, NetworkSecurity} | PASS |
| T16 | Untyped Khaled is inferred to be a Student | Khaled ∈ Student = True | Khaled ∈ Student = True | PASS |
| T17 | Khaled's record is not closed -> no recommendation can be proven | Eligible = {CalculusI, ComputerNetworks, DiscreteMath, ProgrammingI, ProgrammingII}; Recommended = {} | Eligible = {CalculusI, ComputerNetworks, DiscreteMath, ProgrammingI, ProgrammingII}; Recommended = {} | PASS |
| C01 | Mariam passes Algorithms -> becomes a graduation candidate | Before: False -> After: True | Before: False -> After: True | PASS |
| C02 | Sara passes the Programming I retake and raises GPA to 2.3 | Risk True->False; eligible by prerequisites {ComputerNetworks, ProbabilityStatistics, ProgrammingII}; Dr_Hassan flag True->False | Risk True->False; eligible by prerequisites {ComputerNetworks, ProbabilityStatistics, ProgrammingII}; Dr_Hassan flag True->False | PASS |
| C03 | Ali fails Programming II (a core course) | Ali risk False->True; Dr_Laila flag False->True | Ali risk False->True; Dr_Laila flag False->True | PASS |
| C04 | Closing Khaled's record lets the reasoner prove what he has NOT passed | Recommended {} -> {CalculusI, ComputerNetworks, DiscreteMath, ProgrammingII} | Recommended {} -> {CalculusI, ComputerNetworks, DiscreteMath, ProgrammingII} | PASS |
| C05 | Adding a passed course but forgetting to update the closure axiom | Inconsistent | Inconsistent | PASS |

**DL query results (verified with HermiT):**

| # | DL Query | Answer (instances) |
|---|---|---|
| Q1 | `AcademicRisk` | Sara |
| Q2 | `isEligibleFor value Algorithms` | Mariam, Omar |
| Q3 | `recommendedFor value Ahmed` | ComputerNetworks, ProbabilityStatistics, ProgrammingII |
| Q4 | `GraduationCandidate` | Omar, Youssef |
| Q5 | `Course and requiresPriorCourse value ProgrammingI` | AdvancedDatabases, Algorithms, ArtificialIntelligence, ComputerNetworks, DataStructures, DatabaseSystems, NetworkSecurity, ProgrammingII |
| Q6 | `AcademicAdvisor and advises some AcademicRisk` | Dr_Hassan |
| Q7 | `Student and hasFailedCourse some CoreCourse` | Sara |
| Q8 | `studiedInDepartment value Dept_InformationTechnology` | Nour, Youssef |
| Q9 | `GatewayCourse` | Algorithms, CalculusI, ComputerNetworks, DataStructures, DatabaseSystems, DiscreteMath, ProbabilityStatistics, ProgrammingI, ProgrammingII |
| Q10 | `ComputerScienceStudent and hasPassedCourse value ProgrammingI and not (hasPassedCourse value ProgrammingII)` | Ahmed |

## Changed-fact demonstration

![Chain of inference triggered by one new fact (test C03 / Demo A)](../Diagrams/06_inference_chain_demo.png){width=85%}

# 13. Screenshots

The application screenshots below are real captures of the running app. *Add your own Protégé screenshots here (class hierarchy with the reasoner on, Sara's inferred types in yellow, the DL Query tab, and the explanation window), since these must be taken on your machine.*

![Overview – Sara is inferred as AcademicRisk, with the rules that fired](screenshots/app_05_overview_sara_risk.png)

![Eligibility and recommendations for Ahmed](screenshots/app_02_eligibility_ahmed.png)

![Registration workflow – Ali's request for Database Systems is rejected because HermiT did not infer isEligibleFor](screenshots/app_03_registration_rejected_ali.png)

![Graduation progress – Omar is a GraduationCandidate](screenshots/app_04_graduation_omar.png)

![Academic pathway graph coloured by Sara's inferred status](screenshots/app_06_pathway_sara.png)

![What-if: Sara passes the retake and her GPA rises to 2.3 – HermiT withdraws AcademicRisk](screenshots/app_08_whatif_sara_after.png)

# 14. Limitations and Future Improvements

| Limitation | Why | Possible improvement |
|---|---|---|
| One eligibility/recommendation class per course | OWL cannot quantify over "all prerequisites of X" generically (that needs rules with negation) | SWRL plus closure, or SHACL/SPARQL validation |
| Graduation rules restate each program's required courses | Same reason: no generic "for every required course" in OWL DL | Generate the axioms from data (already scripted) |
| Closure axioms must be updated when the record changes | Price of the Open World Assumption | The app regenerates them automatically; a production system would generate them from the registrar database |
| No grades, semesters taken, co-requisites or credit limits | Kept within project scope | Add data properties and SWRL rules |
| Small fictional dataset | Brief allows sample data | Import a real (anonymised) catalogue |
| Reasoning time grows with data | HermiT is complete but expensive | Use OWL 2 EL/RL profiles or materialise results nightly |

# 15. Conclusion

The Smart University Academic Advisor shows how symbolic AI can solve a real advising problem. The rules live in the ontology as explicit logic, and HermiT derives every conclusion: eligibility, risk, graduation, recommendations and pathways. Because the conclusions are inferred, changing one fact (a failed course, a passed retake) automatically updates every dependent conclusion, and the reasoner can explain why. The project covers all brief requirements (problem definition, ontology modelling, reasoning, queries, testing with changed facts, reproducible delivery) and adds an integrated application that uses reasoner-derived results in a visible registration workflow.

# Appendix A – How to reproduce

See `README.md`: open the OWL file in Protégé and start HermiT; or run `python run_tests.py`, `python run_queries.py` and `streamlit run app.py`.
