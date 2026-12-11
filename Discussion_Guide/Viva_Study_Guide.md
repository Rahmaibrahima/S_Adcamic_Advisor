---
title: "Viva & Discussion Study Guide"
subtitle: "Smart University Academic Advisor – CF321 Fundamentals of AI, Project 2"
---

# How to use this guide

Read Parts 1–4 to **understand** the project, rehearse Part 5 (the live demo) at least twice in Protégé, then test yourself on Part 6 (40 questions). Every example uses our real ontology and our real HermiT results.

**The discussion is scored 4 points for the team and 6 points individually.** Each member must be able to (1) explain any inference, (2) change a fact live and explain the new result, and (3) answer theory questions about OWL and reasoning.

---

# Part 1 – The project in one minute

**What is it?** A knowledge-based academic advisor. We describe the university (students, courses, prerequisites, programs, departments, advisors) as an **OWL ontology** in **Protégé**. The **HermiT reasoner** then *derives* answers we never typed in.

**What problem does it solve?** It answers five advising questions automatically:

1. Which courses can a student register for? (**Eligibility**)
2. Who is at academic risk, and which advisor must follow up? (**Risk detection**)
3. Can the student graduate? (**Graduation progress**)
4. What should the student take next? (**Recommendations**)
5. Which courses unlock which? (**Academic pathway**)

**Elevator pitch for the doctor:** *"We never wrote 'Sara is at risk'. We wrote the rule: a student with a GPA below 2.0 or an outstanding failure in a core course is at academic risk. We recorded Sara's facts, and HermiT concluded she is at risk. If we change her facts, the conclusion changes automatically."*

---

# Part 2 – How the system works, step by step

## 2.1 Workflow from input to output

| Step | What happens | Where |
|---|---|---|
| 1. Input facts | Students' passed/failed courses, GPA, program, advisor; course prerequisites; program requirements | `Dataset/sample_data.json` → OWL individuals |
| 2. Rules | Defined classes, e.g. `AcademicRisk ≡ LowGPAStudent ⊔ FailedCoreCourseStudent` | `smart_academic_advisor.owl` (TBox) |
| 3. Reasoning | HermiT checks consistency, classifies classes, finds each individual's classes and property values | Protégé → Reasoner → Start reasoner |
| 4. Output | Inferred types (yellow in Protégé), DL Query answers, app screens | Protégé / app |

## 2.2 Worked example: why is Ahmed eligible for Programming II?

* **Fact (ABox):** `Ahmed hasPassedCourse ProgrammingI`.
* **Rule (TBox):** `EligibleFor_ProgrammingII ≡ Student and (hasPassedCourse value ProgrammingI)`.
* **Reasoning:** Ahmed is a Student and has the required value, so he satisfies the definition and HermiT puts him in `EligibleFor_ProgrammingII`.
* **Extra axiom:** `EligibleFor_ProgrammingII SubClassOf isEligibleFor value ProgrammingII`, so HermiT also infers the property assertion `Ahmed isEligibleFor ProgrammingII`.

## 2.3 Worked example: a chain of inference (Demo A)

New fact: `Ali hasFailedCourse ProgrammingII`.

1. `BSc_InformationSystems requiresCourse ProgrammingII` → through the inverse, `ProgrammingII isRequiredBy BSc_InformationSystems` → `ProgrammingII ∈ CoreCourse`.
2. Ali failed a CoreCourse → `Ali ∈ FailedCoreCourseStudent` → `Ali ∈ AcademicRisk`.
3. `Ali advisedBy Dr_Laila` → inverse → `Dr_Laila advises Ali` → `Dr_Laila ∈ AdvisorWithAtRiskStudents`.

One fact, five derived conclusions. **This is the core idea of the whole project.**

---

# Part 3 – Every part of the ontology explained

## 3.1 Classes

| Class | Type | Meaning / why it exists |
|---|---|---|
| Person → Student, AcademicAdvisor | primitive | The people. Student and AcademicAdvisor are disjoint. |
| Course → ProgrammingCourse, NetworkingCourse, DatabaseCourse, MathematicsCourse, AICourse | primitive | Course categories (disjoint). |
| Department, AcademicProgram | primitive | Their members are individuals (3 departments, 2 programs). |
| AdvancedCourse | defined | `Course and hasPrerequisite some Course`: any course with a prerequisite. |
| GatewayCourse | defined | `Course and isPrerequisiteOf some Course`: a course that unlocks another. |
| CoreCourse | defined | `Course and isRequiredBy some AcademicProgram`: required for graduation. |
| StandingCategory, ProgramCategory, ProgressCategory, EligibilityCategory, RecommendationCategory | primitive (grouping) | Only organise the student categories in the hierarchy. |
| LowGPAStudent | defined | GPA < 2.0 (data range restriction). |
| FailedCoreCourseStudent | defined | Has an outstanding failure in a CoreCourse. |
| AcademicRisk | defined | LowGPAStudent **or** FailedCoreCourseStudent (union). |
| GoodStanding / HonorsStudent | defined | GPA ≥ 2.0 / GPA ≥ 3.5. |
| ComputerScienceStudent / InformationSystemsStudent | defined | Belongs to that program (value restriction). |
| GraduationCandidate_ComputerScience / _InformationSystems | defined | Belongs to the program **and** passed every required course. |
| GraduationCandidate | defined | Union of the two above. |
| AdvancedStandingStudent | defined | Passed **at least 3** AdvancedCourses (qualified cardinality). |
| MultidisciplinaryStudent | defined | Studied in all 3 departments (property chain). |
| AdvisorWithAtRiskStudents | defined | Advisor who advises some AcademicRisk student. |
| EligibleFor_X (9 classes) | defined | Passed every prerequisite of course X. |
| RecommendedFor_X (12 classes) | defined | Eligible for X **and not** passed X. |

Total: **53 classes, 37 of them defined (≡)**.

## 3.2 Object properties

| Property | Domain → Range | Characteristic | Used for |
|---|---|---|---|
| hasPassedCourse | Student → Course | (part of chain) | Eligibility, graduation, recommendations |
| hasFailedCourse | Student → Course | | Risk (outstanding failures only) |
| hasPrerequisite | Course → Course | sub-property of requiresPriorCourse | Direct prerequisite |
| requiresPriorCourse | Course → Course | **transitive** | Full prerequisite chain |
| isPrerequisiteOf / unlocksCourse | Course → Course | **inverses** | "What does this course unlock?" |
| belongsToProgram | Student → Program | **functional** (one program) | Program association, graduation |
| requiresCourse / isRequiredBy | Program ↔ Course | inverses | Graduation, CoreCourse |
| offeredByDepartment | Course → Department | functional | Property chain |
| advisedBy / advises | Student ↔ Advisor | functional / inverse | Advisor alerts |
| studiedInDepartment | Student → Department | **property chain** | Multidisciplinary |
| isEligibleFor | Student → Course | inferred | App registration decision |
| hasRecommendedCourse / recommendedFor | Student ↔ Course | inferred / inverse | Recommendations, DL Query Q3 |

**Characteristics in plain words**

* **Functional:** at most one value. If we gave Sara two different advisors that are declared different, the ontology would become inconsistent.
* **Transitive:** if A requires B and B requires C, then A requires C. `ArtificialIntelligence → Algorithms → DataStructures → ProgrammingII → ProgrammingI`.
* **Inverse:** writing one direction gives you the other for free. We assert `Sara advisedBy Dr_Hassan`; HermiT infers `Dr_Hassan advises Sara`.
* **Property chain:** `hasPassedCourse ∘ offeredByDepartment ⊑ studiedInDepartment`. Nour passed ComputerNetworks, which the IT department offers, so Nour studiedInDepartment Dept_InformationTechnology.

## 3.3 Data properties
`studentName`, `studentID`, `studentGPA` (xsd:decimal, functional), `courseCode`, `courseTitle`, `creditHours`, `courseSemester`. `studentGPA` is the only one that drives reasoning (risk, good standing, honors).

## 3.4 Individuals (our sample data)

| Student | Key facts | What HermiT infers |
|---|---|---|
| Ahmed (CS, 3.1) | passed ProgrammingI, CalculusI, DiscreteMath | GoodStanding; eligible & recommended: ProgrammingII, ComputerNetworks, ProbabilityStatistics |
| Sara (CS, 1.8) | passed CalculusI, DiscreteMath; failed ProgrammingI | **AcademicRisk**, LowGPA, FailedCoreCourse; recommended: ProgrammingI (retake), ProbabilityStatistics |
| Omar (CS, 3.7) | passed 8 courses incl. all 7 CS requirements | **GraduationCandidate**, Honors, AdvancedStanding |
| Mariam (CS, 3.3) | 6 of 7 CS requirements (no Algorithms) | AdvancedStanding; **not** a graduate; recommended Algorithms |
| Ali (IS, 2.4) | passed ProgrammingI only | eligible ProgrammingII, ComputerNetworks; **not** eligible for DatabaseSystems |
| Nour (IS, 2.9) | courses from CS, IT and Math | **MultidisciplinaryStudent** |
| Youssef (IS, 2.2) | all IS requirements; failed NetworkSecurity (elective) | GraduationCandidate; **not** at risk (the elective is not core) |
| Khaled (CS, no GPA) | no class asserted; record open | inferred **Student** (domain); eligible courses but **no recommendations** (OWA) |

Advisors: Dr_Hassan (Ahmed, Sara, Omar, Mariam) is flagged because of Sara; Dr_Laila (Ali, Nour, Youssef) is not.

## 3.5 Special axioms you must be able to explain

**Closure axioms.** Each student with a complete record has a type such as
`hasPassedCourse only {ProgrammingI, CalculusI, DiscreteMath}` (Ahmed).
It means: *every course Ahmed passed is one of these three.* Together with `AllDifferent`, it lets HermiT prove `not (hasPassedCourse value ProgrammingII)`, which recommendations need.

**AllDifferent.** OWL has no Unique Name Assumption: `ProgrammingI` and `ProgrammingII` *could* be the same object unless we say otherwise. `AllDifferent` on courses, departments and programs fixes this.

**Disjointness.** Person, Course, Department and AcademicProgram are disjoint; so are Student/AcademicAdvisor and the course categories. This catches modelling errors (consistency checking).

**Entry-course axiom.** `Student SubClassOf isEligibleFor value ProgrammingI` (and CalculusI, DiscreteMath): every student may take courses with no prerequisites.

---

# Part 4 – Code, tools and design decisions

## 4.1 Languages and tools

| Tool | Why we chose it |
|---|---|
| **OWL 2 DL** | W3C standard, based on Description Logic, **decidable** (the reasoner always terminates). Required by the brief. |
| **Protégé 5.6** | Required editor; built-in HermiT; DL Query tab; explanations. |
| **HermiT** | Complete OWL 2 DL reasoner (hypertableau); supports everything we use: nominals (`{…}`, `value`), data ranges, property chains, qualified cardinality. |
| **Python + Owlready2** | Owlready2 loads OWL files and ships HermiT, so Python can use the *same* reasoner as Protégé. |
| **Streamlit** | Builds a web UI in pure Python, ideal for the bonus app. |
| **Graphviz** | Draws diagrams from code, so they always match the ontology. |

Why not just write if-statements in Python? Because then the *program* holds the knowledge: it can't explain itself, every new question needs new code, and nothing checks consistency. With an ontology the knowledge is declarative, reusable, checkable and explainable. That is the AI concept of **knowledge representation and reasoning**.

## 4.2 Files and functions

| File | Main parts | Explanation |
|---|---|---|
| `build_ontology.py` | `build(data)` | Creates the classes, properties, individuals and all defined classes; saves RDF/XML. Constants: `GPA_RISK_THRESHOLD = 2.0`, `GPA_HONORS_THRESHOLD = 3.5`, `ADVANCED_STANDING_MIN = 3`. Eligibility, recommendation and graduation classes are generated in loops from the data. |
| `reasoner_service.py` | `find_java()` | Finds Java: `JAVA_EXE` variable → PATH → Protégé's bundled JRE. |
| | `load_world()` | Loads the OWL file into a fresh, isolated `World` (no leftovers between runs). |
| | `apply_changes(onto, changes)` | Applies what-if facts (passed, failed, GPA) and **regenerates the closure axiom** so it matches. |
| | `run_reasoner(world)` | `sync_reasoner(world, infer_property_values=True)`: runs HermiT. |
| | `extract_results(onto)` | **Reads** inferred classes (`is_a` + ancestors) and inferred property values into a dictionary. No rule logic. |
| | `reason(changes)` | One call: load → change → reason → extract. Returns `{"inconsistent": True}` if HermiT finds a contradiction. |
| `run_tests.py` | `add(...)` | Records ID, input, expected, actual, PASS/FAIL. 17 inference tests + 5 changed-fact tests. |
| `run_queries.py` | `QUERIES` list | Each DL query as Manchester text plus the same expression in Python; added as a temporary defined class `Q_x`, then its instances are read. |
| `export_results.py` | | Saves the inferences to JSON (the app's offline fallback; the brief allows "a repeatable reasoning and export workflow"). |
| `app.py` | `run_reasoning()` (cached), tabs | UI. Key line: `eligible = req in S["isEligibleFor_property"]`, so registration is decided by the reasoner. The What-if tab calls `reason(changes)` and shows gained and withdrawn classes. |
| `make_diagrams.py` | | Writes the `.dot` sources and renders the PNGs. |

## 4.3 Database?
There is no SQL database. The ontology is the knowledge base: individuals ≈ rows, object properties ≈ foreign keys (e.g. `advisedBy` ≈ `advisor_id`). The difference is that OWL adds **logical inference** and **consistency checking**, which a relational database does not do.

## 4.4 Dataset
Fictional sample data (allowed by the brief): 12 courses, 3 departments, 2 programs, 2 advisors, 8 students. Each student was **designed to test a specific rule**, including negative cases (Youssef: failure that is not risk; Mariam: almost-graduate; Ali: missing prerequisite) and an OWA case (Khaled).

## 4.5 How we evaluated it
* **Consistency:** HermiT reports the ontology consistent and no class unsatisfiable.
* **22 automated tests** compare expected and actual HermiT results: **22/22 pass** (`Documentation/Test_Results.md`).
* **10 DL queries** with verified answers (`Ontology/DL_Queries.md`).
* **Changed-fact tests** C01–C05 show conclusions appearing, disappearing and an inconsistency being detected.

There is no "accuracy %": a logical reasoner is **sound and complete** with respect to the axioms. If a conclusion is wrong, the *model* (our axioms or facts) is wrong, not the reasoner. Testing therefore checks that our model says what we meant.

## 4.6 Design decisions and problems we solved
1. **Property chain + cardinality is illegal in OWL 2 DL.** Our first `MultidisciplinaryStudent` used `studiedInDepartment min 3 Department`, and HermiT refused: "non-simple property in cardinality restriction". A property defined by a chain is *non-simple*, and OWL 2 DL forbids counting with non-simple properties to stay decidable. We replaced it with three `value` restrictions.
2. **Negation needs closure (OWA).** Recommendations require "not passed", so we added closure axioms. Khaled shows what happens without one.
3. **"Failed" means outstanding.** If Sara retakes and passes, we move the fact to `hasPassedCourse`; otherwise she would stay at risk forever.
4. **Entry courses.** Instead of letting the app approve courses without prerequisites, we added the axiom `Student ⊑ isEligibleFor value <entry course>`, so every decision is a reasoner fact.
5. **One class per course.** OWL cannot say "for *every* prerequisite of X" generically, so we generate one eligibility class per course from the data.

---

# Part 5 – Live demo script (rehearse this)

Full version: `Ontology/Demo_Playbook.md`. Short version:

1. **Open** `smart_academic_advisor.owl` → Reasoner → HermiT → **Start reasoner**.
2. **Show a fact:** Entities → Individuals → **Sara**. Point at the yellow `AcademicRisk`. Click **?** to show the explanation: `Sara hasFailedCourse ProgrammingI`, `CoreCourse ≡ …`, `FailedCoreCourseStudent ≡ …`, `AcademicRisk ≡ …`.
3. **Run a query:** DL Query → `AcademicRisk` → Execute → **Sara**.
4. **Change a fact (Demo A):** Ali → + Object property assertion → `hasFailedCourse ProgrammingII` → **Ctrl+R**. Ali becomes AcademicRisk; Dr_Laila becomes AdvisorWithAtRiskStudents. Explain the chain.
5. **Undo** and rerun → the conclusions disappear.
6. (If time) **App:** `streamlit run app.py` → Registration: Ali requests Database Systems → **Rejected** (missing ProgrammingII). What-if: make the same change → the same new inferences appear.

**Suggested split for a team of 3–4** (each person owns one module and can demo it):

| Member | Owns | Must be able to demo |
|---|---|---|
| 1 | Ontology structure: classes, properties, characteristics, disjointness | Explain the hierarchy; show inverse/transitive inferences (Q5 pathway) |
| 2 | Eligibility + recommendations, closure axioms, OWA | Demo B (Mariam) or Demo E (Khaled) |
| 3 | Risk detection, advisor alerts, graduation | Demo A (Ali) and Demo C (Sara) |
| 4 | Testing, DL queries, Python app | Run `run_tests.py`; show the app registration + what-if |

---

# Part 6 – 40 likely viva questions with answers

## General project questions

**1. What does your project do?**
It is a knowledge-based academic advisor. We model the university in an OWL ontology, and the HermiT reasoner infers which courses each student can take, who is at risk, who can graduate, what to take next and how courses connect.

**2. Who is the user?**
Students, who see their eligibility and recommendations, and academic advisors, who see at-risk students and graduation candidates.

**3. Where is the AI in your project?**
In **automated logical reasoning** over a **knowledge representation**. The conclusions are not programmed; HermiT deduces them from the facts and axioms. This is symbolic AI (knowledge-based systems), the topic of Project 2.

**4. Show me one inference and explain it.**
Sara ∈ AcademicRisk. Facts: Sara hasFailedCourse ProgrammingI; GPA 1.8. Axioms: ProgrammingI is a CoreCourse (required by a program); `FailedCoreCourseStudent ≡ Student ⊓ ∃hasFailedCourse.CoreCourse`; `LowGPAStudent ≡ … GPA < 2.0`; `AcademicRisk ≡ LowGPAStudent ⊔ FailedCoreCourseStudent`. HermiT derives that Sara is in both sub-classes, hence in AcademicRisk.

**5. What happens if you change a fact?**
The reasoner recomputes everything. If Ali fails ProgrammingII, he becomes AcademicRisk and his advisor Dr_Laila becomes AdvisorWithAtRiskStudents. If we remove the fact, both conclusions disappear.

**6. Why did you choose this domain?**
It has clear, rule-based knowledge (prerequisites, requirements, thresholds), which suits ontologies, and it gives many different inference types: classification, chains, inverses, transitivity, cardinality and negation.

## Ontology and OWL fundamentals

**7. What is an ontology?**
A formal, explicit specification of the concepts in a domain, their relationships and their instances, written in a logic-based language (OWL) so that machines can reason with it.

**8. What is the difference between TBox and ABox?**
TBox = terminology (classes, properties, rules), e.g. `AcademicRisk ≡ …`. ABox = assertions about individuals, e.g. `Sara hasFailedCourse ProgrammingI`.

**9. Class vs individual?**
A class is a set (Student). An individual is a member (Sara). Courses are individuals in our model because students relate to *specific* courses.

**10. Object property vs data property?**
An object property links two individuals (`Sara advisedBy Dr_Hassan`). A data property links an individual to a literal value (`Sara studentGPA 1.8`).

**11. What is the difference between SubClassOf and EquivalentTo?**
SubClassOf gives necessary conditions only: members must satisfy them, but satisfying them doesn't make you a member. EquivalentTo gives necessary **and sufficient** conditions, so the reasoner can *classify* individuals into the class. All our rule classes use EquivalentTo; otherwise nothing would be inferred.

**12. What does `some` mean? `only`? `value`?**
`hasFailedCourse some CoreCourse`: at least one failed course is a CoreCourse (existential ∃). `hasPassedCourse only {…}`: every passed course is in the list (universal ∀). It does not say any exist. `hasPassedCourse value ProgrammingI`: has this specific individual as a value.

**13. What is a defined class in your ontology? Give one.**
`CoreCourse ≡ Course and isRequiredBy some AcademicProgram`. We never typed "ProgrammingI is core"; HermiT infers it because a program requires it.

**14. What is a domain and range? What did the reasoner infer from them?**
Domain = the class of subjects; range = the class of objects. Khaled has no asserted class, but he has `hasPassedCourse`, whose domain is Student, so HermiT infers Khaled is a Student.

**15. Explain the property characteristics you used.**
Functional (`belongsToProgram`, `advisedBy`: one value), transitive (`requiresPriorCourse`), inverse (`advises`/`advisedBy`, `isRequiredBy`/`requiresCourse`, `isPrerequisiteOf`/`hasPrerequisite`, `recommendedFor`/`hasRecommendedCourse`), sub-property (`hasPrerequisite ⊑ requiresPriorCourse`), and a property chain (`studiedInDepartment`).

**16. What is a property chain? Example?**
A rule that composes properties: `hasPassedCourse ∘ offeredByDepartment ⊑ studiedInDepartment`. Nour passed ComputerNetworks; ComputerNetworks is offered by the IT department; so Nour studiedInDepartment IT.

**17. Why is requiresPriorCourse transitive and hasPrerequisite not?**
hasPrerequisite means *direct* prerequisite: AI's direct prerequisite is only Algorithms. requiresPriorCourse means the *whole chain*. Making the direct property transitive would mislabel indirect courses as direct prerequisites, and eligibility would demand every course in the chain explicitly.

## Reasoning questions

**18. What is a reasoner? Which one did you use and why?**
Software that derives logical consequences from an ontology. We used HermiT: it is complete for OWL 2 DL, supports all our constructs (nominals, data ranges, property chains, qualified cardinality) and is built into Protégé.

**19. What does the reasoner do when you click Start reasoner?**
(1) Consistency check: is there a contradiction? (2) Classification: computes the full class hierarchy. (3) Realisation: finds all classes of each individual. It also infers property values (inverse, transitive, chains).

**20. What is consistency? Show an inconsistency.**
An ontology is consistent if it has at least one model, i.e. no contradiction. Demo D: add `Ahmed hasPassedCourse ProgrammingII` without updating his closure `only {ProgrammingI, CalculusI, DiscreteMath}`. Courses are AllDifferent, so this is a contradiction and HermiT reports the ontology inconsistent.

**21. What is the Open World Assumption?**
Missing information is unknown, not false. If the ontology doesn't say Khaled passed Calculus, he *might* have. Databases use the Closed World Assumption (missing = false).

**22. How did OWA affect your project and how did you solve it?**
Recommendations need "has *not* passed X", which OWL can't conclude from silence. We added **closure axioms** (`hasPassedCourse only {…}`) and **AllDifferent**. Khaled has no closure, so he gets eligibility but no recommendations; adding a closure makes the recommendations appear (test C04).

**23. What is the Unique Name Assumption, and does OWL have it?**
UNA = different names refer to different objects. OWL does **not** have it, so we declared `AllDifferent` for courses, departments and programs. Without it, cardinality (`min 3`) and closure-based negation would not work.

**24. Did the reasoner infer anything about classes, not just individuals?**
Yes. Classification found subsumptions we never wrote, e.g. `GraduationCandidate ⊑ AdvancedStandingStudent` (every graduate in both programs has passed at least three advanced courses) and `RecommendedFor_Algorithms ⊑ EligibleFor_Algorithms`.

**25. What is DL Query and what does `recommendedFor value Ahmed` return?**
A Protégé tab that asks the reasoner for members of a class expression. That query returns the courses whose `recommendedFor` includes Ahmed: ComputerNetworks, ProbabilityStatistics, ProgrammingII.

**26. Why is OWL 2 DL decidable, and what restriction did you hit?**
It restricts expressiveness so reasoning always terminates. One rule: no cardinality restrictions on **non-simple** properties (transitive or chain-defined). Our first version used `studiedInDepartment min 3`, and HermiT rejected it. We rewrote the class with value restrictions.

**27. Is reasoning monotonic? What does that mean here?**
Yes. Adding facts never removes conclusions; it can only add conclusions or create an inconsistency. Conclusions disappear only when facts are *removed or changed* (e.g. deleting Sara's failure).

## Algorithm and implementation questions

**28. How does HermiT work internally (briefly)?**
It uses a **hypertableau** calculus. To check whether X is a member of class C, it tries to build a model where X is *not* in C. If every attempt hits a contradiction, X must be in C. Blocking techniques guarantee termination.

**29. How does your Python app get results from the ontology?**
`reasoner_service.py` loads the OWL file with Owlready2, calls `sync_reasoner()`, which runs the same HermiT as Protégé, and reads the inferred classes and property values. The app only displays them.

**30. Does your app calculate eligibility in Python?**
No. Registration approval is `req in S["isEligibleFor_property"]`, the inferred property. Even entry courses come from the ontology axiom `Student ⊑ isEligibleFor value ProgrammingI`. The "missing prerequisites" text is only an explanation shown after the reasoner's decision.

**31. How does the What-if feature work?**
It loads a fresh in-memory copy of the ontology, changes the student's facts, regenerates the closure axiom, runs HermiT again and shows which classes were gained or withdrawn. The OWL file on disk is not modified.

**32. Why did you generate the OWL file with a script?**
Reproducibility: one command rebuilds the same ontology, and the 21 per-course classes are generated without typing errors. The output is a standard OWL file that we open, inspect and edit in Protégé.

**33. What does `infer_property_values=True` do?**
It asks HermiT to also return inferred object-property assertions (e.g. `Dr_Laila advises Ali`, `Ahmed isEligibleFor ProgrammingII`), not just class memberships.

## Dataset, testing and evaluation

**34. Where is your data from?**
It is fictional sample data, as the brief allows: 12 courses, 3 departments, 2 programs, 2 advisors and 8 students, each student designed to test a specific rule.

**35. How did you test the system?**
22 automated tests, each with input facts, expected result and actual HermiT result: 17 inference tests (positive and negative) and 5 changed-fact tests. 22/22 pass. We also verified 10 DL queries.

**36. Give a negative test and why it matters.**
T05: Youssef failed NetworkSecurity but is **not** AcademicRisk, because NetworkSecurity is an elective (not CoreCourse). It proves the rule is precise rather than "any failure = risk".

**37. How do you know the results are correct?**
We wrote each expected result from the rule definitions by hand *before* comparing it with HermiT's output. The reasoner is sound and complete, so agreement means our axioms express what we intended.

## Design decisions and limitations

**38. Why one EligibleFor class per course? Isn't that repetitive?**
OWL DL cannot express "a student is eligible for X if they passed *every* prerequisite of X" for an arbitrary X. That universal-over-data rule needs negation-as-failure or rules beyond OWL DL. One class per course is the standard OWL solution, and we generate the classes automatically from the data.

**39. What are the limitations?**
Closure axioms must be kept in sync with the record (OWA); the graduation requirements are restated per program; there are no grades history, co-requisites or credit limits; the dataset is small and fictional; and reasoning cost grows with data size.

**40. How would you improve it?**
Add SWRL rules (e.g. credit limits), import a real anonymised catalogue, generate closure axioms automatically from a registrar database, add semesters and grades, and use SPARQL for reporting queries.

---

# Part 7 – Key terms cheat-sheet

| Term | One-line meaning |
|---|---|
| OWL 2 DL | Web Ontology Language, Description Logic profile: expressive and decidable |
| Description Logic | Family of logics behind OWL (ours uses SROIQ(D) features) |
| TBox / ABox | Rules and terms / facts about individuals |
| Defined class (≡) | Necessary + sufficient conditions → reasoner can classify |
| Existential (some, ∃) | At least one value of that type |
| Universal (only, ∀) | All values (if any) are of that type |
| hasValue (value) | Has this specific individual/literal |
| Nominal ({a, b}) | A class listing exact individuals |
| Qualified cardinality | `min 3 hasPassedCourse AdvancedCourse` |
| Closure axiom | `only {…}` listing all values → enables negation |
| OWA / CWA | Unknown ≠ false / unknown = false |
| UNA | Different names = different things (OWL doesn't assume it) |
| Consistency | No contradiction |
| Classification | Computing the class hierarchy |
| Realisation | Computing each individual's classes |
| Hypertableau | HermiT's reasoning algorithm |
| Monotonic | Adding facts never retracts conclusions |
