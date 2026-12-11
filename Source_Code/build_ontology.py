"""
build_ontology.py
-----------------
Builds the OWL ontology  Ontology/smart_academic_advisor.owl  from the fictional
sample data in  Dataset/sample_data.json.

Why a script?  So the ontology is 100% reproducible: anyone can regenerate the
exact same OWL file with one command.  The generated file is a normal OWL 2
(RDF/XML) file that you open, inspect and edit in Protégé.

Run:   python build_ontology.py
"""

import json
from pathlib import Path

from owlready2 import (
    get_ontology, Thing, ObjectProperty, DataProperty, FunctionalProperty,
    TransitiveProperty, AllDisjoint, AllDifferent, Not, OneOf,
    ConstrainedDatatype, PropertyChain, comment, label,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "Dataset" / "sample_data.json"
OWL_FILE = ROOT / "Ontology" / "smart_academic_advisor.owl"
IRI = "http://www.cf321-project.org/smart-academic-advisor.owl#"

GPA_RISK_THRESHOLD = 2.0     # GPA below this  -> LowGPAStudent  -> AcademicRisk
GPA_HONORS_THRESHOLD = 3.5   # GPA at/above this -> HonorsStudent
ADVANCED_STANDING_MIN = 3    # passed >= 3 advanced courses -> AdvancedStandingStudent


def build(data: dict, out_file: Path = OWL_FILE):
    onto = get_ontology(IRI)

    with onto:
        # ============================================================
        # 1. CLASS HIERARCHY (TBox)
        # ============================================================
        class Person(Thing):
            comment = ["A person in the university."]

        class Student(Person):
            comment = ["A person enrolled in an academic program."]

        class AcademicAdvisor(Person):
            comment = ["A faculty member who advises students."]

        class Course(Thing):
            comment = ["A course in the fictional catalogue."]

        class ProgrammingCourse(Course): pass
        class NetworkingCourse(Course): pass
        class DatabaseCourse(Course): pass
        class MathematicsCourse(Course): pass
        class AICourse(Course): pass

        class Department(Thing):
            comment = ["An academic department that offers courses."]

        class AcademicProgram(Thing):
            comment = ["A degree program (e.g. B.Sc. Computer Science)."]

        # Top-level kinds of things are disjoint: nothing can be both a Person and a Course.
        AllDisjoint([Person, Course, Department, AcademicProgram])
        AllDisjoint([Student, AcademicAdvisor])
        AllDisjoint([ProgrammingCourse, NetworkingCourse, DatabaseCourse,
                     MathematicsCourse, AICourse])

        # ============================================================
        # 2. OBJECT PROPERTIES
        # ============================================================
        class hasPassedCourse(ObjectProperty):
            domain = [Student]; range = [Course]
            comment = ["The student has successfully completed (passed) the course."]

        class hasFailedCourse(ObjectProperty):
            domain = [Student]; range = [Course]
            comment = ["The student has an OUTSTANDING failure in the course (not yet cleared by a retake)."]

        class requiresPriorCourse(ObjectProperty, TransitiveProperty):
            domain = [Course]; range = [Course]
            comment = ["Transitive: course X needs course Y directly OR indirectly (the whole prerequisite chain)."]

        class hasPrerequisite(requiresPriorCourse):
            domain = [Course]; range = [Course]
            comment = ["Direct prerequisite. Sub-property of the transitive requiresPriorCourse."]

        class isPrerequisiteOf(ObjectProperty):
            inverse_property = hasPrerequisite
            comment = ["Inverse of hasPrerequisite: course Y directly unlocks course X."]

        class unlocksCourse(ObjectProperty):
            inverse_property = requiresPriorCourse
            comment = ["Inverse of requiresPriorCourse: everything a course eventually opens up."]

        class belongsToProgram(ObjectProperty, FunctionalProperty):
            domain = [Student]; range = [AcademicProgram]

        class offeredByDepartment(ObjectProperty, FunctionalProperty):
            domain = [Course]; range = [Department]

        class programOfDepartment(ObjectProperty):
            domain = [AcademicProgram]; range = [Department]

        class requiresCourse(ObjectProperty):
            domain = [AcademicProgram]; range = [Course]
            comment = ["Graduation requirement: the program requires this course."]

        class isRequiredBy(ObjectProperty):
            inverse_property = requiresCourse

        class advisedBy(ObjectProperty, FunctionalProperty):
            domain = [Student]; range = [AcademicAdvisor]

        class advises(ObjectProperty):
            inverse_property = advisedBy

        class studiedInDepartment(ObjectProperty):
            domain = [Student]; range = [Department]
            comment = ["Inferred by property chain: hasPassedCourse o offeredByDepartment."]

        # Property chain: if S passed C and C is offered by D, then S studied in D.
        studiedInDepartment.property_chain.append(
            PropertyChain([hasPassedCourse, offeredByDepartment]))

        class isEligibleFor(ObjectProperty):
            domain = [Student]; range = [Course]
            comment = ["Inferred: the student satisfies every modeled prerequisite of the course."]

        class hasRecommendedCourse(ObjectProperty):
            domain = [Student]; range = [Course]
            comment = ["Inferred: the student is eligible for the course AND has not passed it."]

        class recommendedFor(ObjectProperty):
            inverse_property = hasRecommendedCourse
            comment = ["Inverse view: course -> students it is recommended for."]

        # ============================================================
        # 3. DATA PROPERTIES
        # ============================================================
        class studentName(DataProperty, FunctionalProperty):
            domain = [Person]; range = [str]
        class studentID(DataProperty, FunctionalProperty):
            domain = [Student]; range = [str]
        class studentGPA(DataProperty, FunctionalProperty):
            domain = [Student]; range = [float]
        class courseCode(DataProperty, FunctionalProperty):
            domain = [Course]; range = [str]
        class courseTitle(DataProperty, FunctionalProperty):
            domain = [Course]; range = [str]
        class creditHours(DataProperty, FunctionalProperty):
            domain = [Course]; range = [int]
        class courseSemester(DataProperty, FunctionalProperty):
            domain = [Course]; range = [int]
            comment = ["Recommended semester in the study plan."]

        # ============================================================
        # 4. INDIVIDUALS (ABox) – departments, courses, programs, advisors
        # ============================================================
        type_map = {"ProgrammingCourse": ProgrammingCourse, "NetworkingCourse": NetworkingCourse,
                    "DatabaseCourse": DatabaseCourse, "MathematicsCourse": MathematicsCourse,
                    "AICourse": AICourse}

        depts = {k: Department(k, label=[v]) for k, v in data["departments"].items()}

        courses = {}
        for name, c in data["courses"].items():
            ind = type_map[c["type"]](name)
            ind.label = [f'{c["code"]} {c["title"]}']
            ind.courseCode = c["code"]
            ind.courseTitle = c["title"]
            ind.creditHours = c["credits"]
            ind.courseSemester = c["semester"]
            ind.offeredByDepartment = depts[c["department"]]
            courses[name] = ind
        for name, c in data["courses"].items():
            courses[name].hasPrerequisite = [courses[p] for p in c["prerequisites"]]

        programs = {}
        for name, p in data["programs"].items():
            ind = AcademicProgram(name, label=[p["title"]])
            ind.programOfDepartment = [depts[p["department"]]]
            ind.requiresCourse = [courses[c] for c in p["required"]]
            programs[name] = ind

        advisors = {}
        for name, a in data["advisors"].items():
            ind = AcademicAdvisor(name, label=[a["name"]])
            ind.studentName = a["name"]
            advisors[name] = ind

        # No Unique Name Assumption in OWL -> state explicitly that these are different things.
        AllDifferent(list(courses.values()))
        AllDifferent(list(depts.values()))
        AllDifferent(list(programs.values()))

        # ============================================================
        # 5. DEFINED CLASSES (the reasoning rules)
        #    Each uses  equivalent_to  = necessary AND sufficient conditions,
        #    so the reasoner can CLASSIFY individuals into them.
        # ============================================================
        # ---- 5a. Course-level inferences (Academic Pathway module) ----
        class AdvancedCourse(Course):
            equivalent_to = [Course & hasPrerequisite.some(Course)]
            comment = ["Defined: any course that has at least one prerequisite."]

        class GatewayCourse(Course):
            equivalent_to = [Course & isPrerequisiteOf.some(Course)]
            comment = ["Defined: any course that directly unlocks at least one other course."]

        class CoreCourse(Course):
            equivalent_to = [Course & isRequiredBy.some(AcademicProgram)]
            comment = ["Defined: any course that at least one program requires for graduation."]

        # ---- 5b. Grouping classes for student categories (organisation only) ----
        class StandingCategory(Student):
            comment = ["Grouping: student categories based on academic standing."]
        class ProgramCategory(Student): pass
        class ProgressCategory(Student): pass
        class EligibilityCategory(Student):
            comment = ["Grouping: one defined class per course with prerequisites."]
        class RecommendationCategory(Student):
            comment = ["Grouping: one defined class per course a student may be recommended."]

        # ---- 5c. Program association ----
        class ComputerScienceStudent(ProgramCategory):
            equivalent_to = [Student & belongsToProgram.value(programs["BSc_ComputerScience"])]
        class InformationSystemsStudent(ProgramCategory):
            equivalent_to = [Student & belongsToProgram.value(programs["BSc_InformationSystems"])]

        # ---- 5d. Academic Risk Detection module ----
        class LowGPAStudent(StandingCategory):
            equivalent_to = [Student & studentGPA.some(
                ConstrainedDatatype(float, max_exclusive=GPA_RISK_THRESHOLD))]
            comment = [f"Defined: GPA < {GPA_RISK_THRESHOLD}."]

        class FailedCoreCourseStudent(StandingCategory):
            equivalent_to = [Student & hasFailedCourse.some(CoreCourse)]
            comment = ["Defined: has an outstanding failure in a CORE course (CoreCourse is itself inferred)."]

        class AcademicRisk(StandingCategory):
            equivalent_to = [LowGPAStudent | FailedCoreCourseStudent]
            comment = ["Defined: low GPA OR failed core course -> needs advisor attention."]

        class GoodStanding(StandingCategory):
            equivalent_to = [Student & studentGPA.some(
                ConstrainedDatatype(float, min_inclusive=GPA_RISK_THRESHOLD))]
            comment = [f"Defined: GPA >= {GPA_RISK_THRESHOLD}."]

        class HonorsStudent(StandingCategory):
            equivalent_to = [Student & studentGPA.some(
                ConstrainedDatatype(float, min_inclusive=GPA_HONORS_THRESHOLD))]
            comment = [f"Defined: GPA >= {GPA_HONORS_THRESHOLD}."]

        class AdvisorWithAtRiskStudents(AcademicAdvisor):
            equivalent_to = [AcademicAdvisor & advises.some(AcademicRisk)]
            comment = ["Defined: an advisor who advises at least one AcademicRisk student (uses inverse property)."]

        # ---- 5e. Progress module ----
        class AdvancedStandingStudent(ProgressCategory):
            equivalent_to = [Student & hasPassedCourse.min(ADVANCED_STANDING_MIN, AdvancedCourse)]
            comment = [f"Defined: passed at least {ADVANCED_STANDING_MIN} advanced courses (qualified cardinality)."]

        # NOTE: studiedInDepartment is defined by a property chain, so OWL 2 DL forbids using it in a
        # cardinality restriction (HermiT rejects "min 3"). We therefore require one value per department.
        class MultidisciplinaryStudent(ProgressCategory):
            equivalent_to = [Student
                             & studiedInDepartment.value(depts["Dept_ComputerScience"])
                             & studiedInDepartment.value(depts["Dept_InformationTechnology"])
                             & studiedInDepartment.value(depts["Dept_Mathematics"])]
            comment = ["Defined: passed courses in all three departments (inferred through the property chain)."]

        # ---- 5f. Graduation Progress module ----
        grad_classes = []
        for pname, p in data["programs"].items():
            short = pname.replace("BSc_", "")
            cond = Student & belongsToProgram.value(programs[pname])
            for c in p["required"]:
                cond = cond & hasPassedCourse.value(courses[c])
            gc = type(f"GraduationCandidate_{short}", (ProgressCategory,), {"namespace": onto})
            gc.equivalent_to = [cond]
            gc.comment = [f"Defined: belongs to {p['title']} AND passed every course it requires."]
            grad_classes.append(gc)

        class GraduationCandidate(ProgressCategory):
            equivalent_to = [grad_classes[0] | grad_classes[1]]

        # ---- 5g. Course Eligibility module ----
        # EligibleFor_X  ==  Student AND (hasPassedCourse value P1) AND ... for every prerequisite Pi of X
        # and it IMPLIES  isEligibleFor value X  (so the reasoner also infers a property assertion).
        for cname, c in data["courses"].items():
            if not c["prerequisites"]:
                # Entry-level course: general axiom  Student ⊑ isEligibleFor value X
                # ("every student may register for an entry course").
                Student.is_a.append(isEligibleFor.value(courses[cname]))
                continue
            cond = Student
            for p in c["prerequisites"]:
                cond = cond & hasPassedCourse.value(courses[p])
            ec = type(f"EligibleFor_{cname}", (EligibilityCategory,), {"namespace": onto})
            ec.equivalent_to = [cond]
            ec.is_a.append(isEligibleFor.value(courses[cname]))
            ec.comment = [f"Defined: passed every modeled prerequisite of {c['code']} {c['title']}."]

        # ---- 5h. Course Recommendation module ----
        # RecommendedFor_X == (eligible for X) AND NOT (hasPassedCourse value X)
        # The NOT part only works for students whose record is CLOSED (see closure axioms below).
        for cname, c in data["courses"].items():
            if c["prerequisites"]:
                base = onto[f"EligibleFor_{cname}"]
            else:
                base = Student            # entry-level course: everybody satisfies it
            rc = type(f"RecommendedFor_{cname}", (RecommendationCategory,), {"namespace": onto})
            rc.equivalent_to = [base & Not(hasPassedCourse.value(courses[cname]))]
            rc.is_a.append(hasRecommendedCourse.value(courses[cname]))
            rc.comment = [f"Defined: eligible for {c['code']} and has not passed it yet."]

        # ============================================================
        # 6. STUDENTS (ABox) + closure axioms
        # ============================================================
        for sname, s in data["students"].items():
            if s.get("untyped"):
                ind = Thing(sname)          # no class asserted: reasoner must infer Student from property domain
            else:
                ind = Student(sname)
            ind.label = [s["name"]]
            ind.studentName = s["name"]
            ind.studentID = s["id"]
            if s["gpa"] is not None:
                ind.studentGPA = float(s["gpa"])
            ind.belongsToProgram = programs[s["program"]]
            if s["advisor"]:
                ind.advisedBy = advisors[s["advisor"]]
            ind.hasPassedCourse = [courses[c] for c in s["passed"]]
            ind.hasFailedCourse = [courses[c] for c in s["failed"]]
            if s["record_closed"]:
                # CLOSURE AXIOM: "these are ALL the courses this student has passed".
                ind.is_a.append(hasPassedCourse.only(OneOf([courses[c] for c in s["passed"]])))

    onto.save(file=str(out_file), format="rdfxml")
    return onto


if __name__ == "__main__":
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    onto = build(data)
    print(f"Ontology written to: {OWL_FILE}")
    print(f"  classes:            {len(list(onto.classes()))}")
    print(f"  object properties:  {len(list(onto.object_properties()))}")
    print(f"  data properties:    {len(list(onto.data_properties()))}")
    print(f"  individuals:        {len(list(onto.individuals()))}")
