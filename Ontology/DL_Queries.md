# DL Queries – Smart University Academic Advisor

How to run in Protégé: **Reasoner → HermiT → Start reasoner**, then open **Window → Tabs → DL Query**, paste the query, tick **Instances** (and *Direct instances* OFF), click **Execute**.

The answers below are the real HermiT results, produced by `Source_Code/run_queries.py`.

## Q1. Which students are at academic risk?

```
AcademicRisk
```

**Expected instances:** Sara

## Q2. Who is eligible to register for Algorithms?

```
isEligibleFor value Algorithms
```

**Expected instances:** Mariam, Omar

## Q3. Which courses are recommended for Ahmed?

```
recommendedFor value Ahmed
```

**Expected instances:** ComputerNetworks, ProbabilityStatistics, ProgrammingII

## Q4. Which students can graduate (completed all requirements of their program)?

```
GraduationCandidate
```

**Expected instances:** Omar, Youssef

## Q5. Which courses does Programming I eventually unlock (academic pathway)?

```
Course and requiresPriorCourse value ProgrammingI
```

**Expected instances:** AdvancedDatabases, Algorithms, ArtificialIntelligence, ComputerNetworks, DataStructures, DatabaseSystems, NetworkSecurity, ProgrammingII

## Q6. Which advisors must follow up an at-risk student?

```
AcademicAdvisor and advises some AcademicRisk
```

**Expected instances:** Dr_Hassan

## Q7. Which students have an outstanding failure in a core course?

```
Student and hasFailedCourse some CoreCourse
```

**Expected instances:** Sara

## Q8. Which students studied in the IT department (property chain)?

```
studiedInDepartment value Dept_InformationTechnology
```

**Expected instances:** Nour, Youssef

## Q9. Which courses are gateway courses (unlock at least one other course)?

```
GatewayCourse
```

**Expected instances:** Algorithms, CalculusI, ComputerNetworks, DataStructures, DatabaseSystems, DiscreteMath, ProbabilityStatistics, ProgrammingI, ProgrammingII

## Q10. Which CS students passed Programming I but have NOT passed Programming II? (closed records only – OWA)

```
ComputerScienceStudent and hasPassedCourse value ProgrammingI and not (hasPassedCourse value ProgrammingII)
```

**Expected instances:** Ahmed

## Notes for the discussion

* **Q3** uses `recommendedFor`, the inverse of `hasRecommendedCourse`. An equivalent form is `inverse (hasRecommendedCourse) value Ahmed`.
* **Q5** works because `requiresPriorCourse` is **transitive** and `hasPrerequisite` is its sub-property.
* **Q10** returns only students whose record is **closed** (closure axiom). Khaled also passed Programming I and is a CS student, but his record is open, so under the Open World Assumption the reasoner cannot prove he has NOT passed Programming II – he is correctly NOT returned.
