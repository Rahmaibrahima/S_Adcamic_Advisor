# Live Demo Playbook (Protégé + HermiT)

The professor's demo rule: **open the OWL file → run the reasoner → show an inferred fact → explain which facts and axioms produced it → change one fact → rerun → explain the new result.**
Every demo below has been verified with HermiT. The matching automated tests are listed for each one.

---

## 0. Setup (before the doctor arrives)

1. Open Protégé, then **File → Open… → `Ontology/smart_academic_advisor.owl`**.
2. **Reasoner → HermiT** (tick it), then **Reasoner → Start reasoner**.
3. Open the **Entities** tab and go to **Individuals by class** (or the *Individuals* sub-tab).
4. Open **Window → Tabs → DL Query** so it is ready.
5. Inferred facts appear with a **yellow background**. Click the **?** icon next to any yellow item to see the explanation (the exact axioms HermiT used). *This is the strongest thing you can show.*

After every change: **Reasoner → Synchronize reasoner** (Ctrl+R).

---

## Demo A – one edit, safest (recommended first)  · test C03
**Story:** Ali fails Programming II.

| Step | What you do | What to say |
|---|---|---|
| Before | Select **Ali** and show his Types: GoodStanding, EligibleFor_ProgrammingII … but **no AcademicRisk**. Select **Dr_Laila**: she is not flagged. | "Ali currently has no failures in core courses and his GPA is 2.4." |
| Change | Ali → *Object property assertions* → **+** → `hasFailedCourse` `ProgrammingII` → OK | "I add one fact: Ali has an outstanding failure in Programming II." |
| Rerun | Ctrl+R | |
| After | Ali now has yellow **FailedCoreCourseStudent** and **AcademicRisk**. **Dr_Laila** now has yellow **AdvisorWithAtRiskStudents**. | "ProgrammingII is inferred as a **CoreCourse** because a program requires it (`CoreCourse ≡ Course and isRequiredBy some AcademicProgram`). So Ali matches `FailedCoreCourseStudent ≡ Student and hasFailedCourse some CoreCourse`, which is part of `AcademicRisk`. Dr_Laila advises Ali (inverse of `advisedBy`), so she matches `AdvisorWithAtRiskStudents ≡ AcademicAdvisor and advises some AcademicRisk`. That is a **three-step chain of inference** from one new fact." |
| Undo | Delete the assertion and press Ctrl+R. Both inferences disappear. | "Remove the fact and the conclusion goes away: OWL reasoning is monotonic, and the conclusion depended only on that fact." |

---

## Demo B – graduation  · test C01
**Story:** Mariam passes Algorithms, the last CS requirement.

1. Before: Mariam is **not** in GraduationCandidate. She is in `EligibleFor_Algorithms` and `RecommendedFor_Algorithms`.
2. Change (2 edits):
   * *Object property assertions* → **+** → `hasPassedCourse` `Algorithms`
   * In *Types*, edit the closure axiom (pencil icon) to:
     `hasPassedCourse only {ProgrammingI, ProgrammingII, DataStructures, CalculusI, DiscreteMath, ProbabilityStatistics, Algorithms}`
3. Ctrl+R → Mariam is now **GraduationCandidate_ComputerScience** and **GraduationCandidate**, and `RecommendedFor_Algorithms` disappears.
4. Explain: `GraduationCandidate_ComputerScience ≡ Student and belongsToProgram value BSc_ComputerScience and hasPassedCourse value ProgrammingI and … and hasPassedCourse value Algorithms` (all 7 requirements).

> Why edit the closure axiom? See Demo D. The closure says "these are ALL the courses she has passed". Adding a new passed course without updating it creates a contradiction.

---

## Demo C – recovery from risk  · test C02
**Story:** Sara passes the Programming I retake and her GPA rises to 2.3.

1. Before: Sara ∈ AcademicRisk, LowGPAStudent, FailedCoreCourseStudent. Dr_Hassan ∈ AdvisorWithAtRiskStudents.
2. Changes:
   * Delete `hasFailedCourse ProgrammingI`
   * Add `hasPassedCourse ProgrammingI`
   * Closure → `hasPassedCourse only {CalculusI, DiscreteMath, ProgrammingI}`
   * Data property `studentGPA` → `2.3` (type xsd:decimal)
3. Ctrl+R → Sara leaves AcademicRisk, becomes GoodStanding and is now eligible for **ProgrammingII** and **ComputerNetworks**. Dr_Hassan is **no longer flagged**.

---

## Demo D – the reasoner catches a contradiction  · test C05
1. Select **Ahmed** → add `hasPassedCourse ProgrammingII` **without** touching his closure axiom.
2. Ctrl+R → Protégé reports the ontology as **inconsistent**.
3. Explain: "Ahmed's closure axiom says he passed **only** {ProgrammingI, CalculusI, DiscreteMath}. All courses are declared **different individuals** (`AllDifferent`), so ProgrammingII cannot be one of them. The new fact contradicts the closure, so the ontology is inconsistent. The reasoner protects data quality."
4. Fix: undo the edit (Ctrl+Z) or update the closure.

---

## Demo E – Open World Assumption (great for theory questions)  · tests T16, T17, C04
1. Select **Khaled**. No class is asserted for him, yet HermiT infers **Student** (from the **domain** of `hasPassedCourse`) and **ComputerScienceStudent**.
2. He is **eligible** for ProgrammingII and ComputerNetworks, but has **no RecommendedFor_…** classes.
3. Explain: "Recommendation needs `not (hasPassedCourse value X)`. OWL uses the **Open World Assumption**: something that is not stated is unknown, not false. Without a closure axiom the reasoner cannot prove Khaled has *not* passed Calculus, so it recommends nothing."
4. Change: add to Khaled's Types `hasPassedCourse only {ProgrammingI}` → Ctrl+R → recommendations appear: CalculusI, ComputerNetworks, DiscreteMath, ProgrammingII.

---

## Quick DL queries to show (full list in `DL_Queries.md`)
```
AcademicRisk
isEligibleFor value Algorithms
recommendedFor value Ahmed
GraduationCandidate
Course and requiresPriorCourse value ProgrammingI
AcademicAdvisor and advises some AcademicRisk
```
