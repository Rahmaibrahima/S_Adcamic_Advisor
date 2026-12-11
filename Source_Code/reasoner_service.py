"""
reasoner_service.py
-------------------
The single bridge between the OWL ontology and everything else (tests, export, app).

    load OWL file  ->  (optionally) change some facts  ->  run HermiT  ->  read INFERRED results

IMPORTANT DESIGN RULE: nothing in this file decides eligibility, risk, graduation or
recommendations. It only READS the class memberships and property values that the
HermiT reasoner inferred.  Python is the messenger, the ontology + reasoner is the brain.
"""

import os
import shutil
import glob
from pathlib import Path

import owlready2
from owlready2 import World, sync_reasoner, OneOf, Restriction, ONLY

ROOT = Path(__file__).resolve().parent.parent
OWL_FILE = ROOT / "Ontology" / "smart_academic_advisor.owl"


# ----------------------------------------------------------------------------
# Java detection (HermiT is a Java program; owlready2 ships the HermiT .jar)
# ----------------------------------------------------------------------------
def find_java() -> str | None:
    """Return a usable java executable: JAVA_EXE env var > PATH > Protégé's bundled JRE."""
    env = os.environ.get("JAVA_EXE")
    if env and Path(env).exists():
        return env
    on_path = shutil.which("java")
    if on_path:
        return on_path
    # Protégé for Windows ships its own Java runtime in  <Protege folder>\jre\bin\java.exe
    patterns = [
        r"C:\Program Files\Protege*\jre\bin\java.exe",
        r"C:\Protege*\jre\bin\java.exe",
        str(Path.home() / "Protege*" / "jre" / "bin" / "java.exe"),
        str(Path.home() / "Downloads" / "Protege*" / "jre" / "bin" / "java.exe"),
        str(Path.home() / "Desktop" / "Protege*" / "jre" / "bin" / "java.exe"),
    ]
    for pat in patterns:
        hits = glob.glob(pat)
        if hits:
            return hits[0]
    return None


JAVA = find_java()
if JAVA:
    owlready2.JAVA_EXE = JAVA


# ----------------------------------------------------------------------------
# Loading and changing facts
# ----------------------------------------------------------------------------
def load_world(owl_file: Path = OWL_FILE):
    """Load the ontology into a fresh, isolated World (no state leaks between runs)."""
    world = World()
    # A plain local path works on Windows, macOS and Linux (a file:// URI can break on Windows drive letters).
    onto = world.get_ontology(str(Path(owl_file).resolve())).load()
    return world, onto


def _remove_closure(ind, prop):
    ind.is_a = [t for t in ind.is_a
                if not (isinstance(t, Restriction) and t.type == ONLY and t.property is prop)]


def apply_changes(onto, changes: dict):
    """
    Apply 'changed facts' to individuals BEFORE reasoning.
    changes = {"Sara": {"passed": [...], "failed": [...], "gpa": 2.3}, ...}
    Any key that is omitted is left unchanged.
    If a student's record is closed, the closure axiom is regenerated automatically so that it
    always matches the new list of passed courses (otherwise the ontology would become inconsistent).
    """
    for sname, ch in (changes or {}).items():
        ind = onto[sname]
        if ind is None:
            raise KeyError(f"Unknown individual: {sname}")
        if "passed" in ch:
            was_closed = any(isinstance(t, Restriction) and t.type == ONLY
                             and t.property is onto.hasPassedCourse for t in ind.is_a)
            _remove_closure(ind, onto.hasPassedCourse)
            ind.hasPassedCourse = [onto[c] for c in ch["passed"]]
            if ch.get("close_record", was_closed) and ch["passed"]:
                ind.is_a.append(onto.hasPassedCourse.only(OneOf([onto[c] for c in ch["passed"]])))
        if "failed" in ch:
            ind.hasFailedCourse = [onto[c] for c in ch["failed"]]
        if "gpa" in ch:
            ind.studentGPA = None if ch["gpa"] is None else float(ch["gpa"])
        if "advisor" in ch:
            ind.advisedBy = onto[ch["advisor"]] if ch["advisor"] else None


def run_reasoner(world):
    """Run HermiT. Raises owlready2.OwlReadyInconsistentOntologyError if the ontology is inconsistent."""
    if not JAVA:
        raise RuntimeError(
            "Java was not found. Install Java (e.g. Eclipse Temurin 17) or set the JAVA_EXE "
            "environment variable to Protégé's bundled java.exe (…\\Protege-5.6.x\\jre\\bin\\java.exe).")
    with world:
        sync_reasoner(world, infer_property_values=True, debug=0)


# ----------------------------------------------------------------------------
# Reading INFERRED results
# ----------------------------------------------------------------------------
def _names(seq):
    return sorted({x.name for x in seq if hasattr(x, "name")})


def _ancestors(ind):
    """All named classes the individual belongs to (asserted + inferred, incl. superclasses)."""
    out = set()
    for c in ind.is_a:
        if hasattr(c, "ancestors"):
            out |= {a.name for a in c.ancestors() if hasattr(a, "name")}
    out.discard("Thing")
    return out


def extract_results(onto) -> dict:
    """Return a JSON-friendly snapshot of everything the reasoner inferred."""
    res = {"students": {}, "courses": {}, "advisors": {}, "programs": {}, "inconsistent": False}

    for ind in onto.individuals():
        classes = _ancestors(ind)
        if "Student" in classes:
            gpa = ind.studentGPA
            res["students"][ind.name] = {
                "name": ind.studentName,
                "id": ind.studentID,
                "gpa": float(gpa) if gpa is not None else None,
                "program": ind.belongsToProgram.name if ind.belongsToProgram else None,
                "advisor": ind.advisedBy.name if ind.advisedBy else None,
                "passed": _names(ind.hasPassedCourse),
                "failed": _names(ind.hasFailedCourse),
                "record_closed": any(isinstance(t, Restriction) and t.type == ONLY for t in ind.is_a),
                "inferred_classes": sorted(classes),
                "status": {
                    "AcademicRisk": "AcademicRisk" in classes,
                    "LowGPAStudent": "LowGPAStudent" in classes,
                    "FailedCoreCourseStudent": "FailedCoreCourseStudent" in classes,
                    "GoodStanding": "GoodStanding" in classes,
                    "HonorsStudent": "HonorsStudent" in classes,
                    "GraduationCandidate": "GraduationCandidate" in classes,
                    "AdvancedStandingStudent": "AdvancedStandingStudent" in classes,
                    "MultidisciplinaryStudent": "MultidisciplinaryStudent" in classes,
                },
                # From class membership  EligibleFor_X / RecommendedFor_X  (reasoner output)
                # Inferred isEligibleFor values: prerequisite courses (via EligibleFor_X classes)
                # + entry courses (via the axiom Student ⊑ isEligibleFor value X).
                "eligible_for": _names(ind.isEligibleFor),
                "eligible_by_prerequisites": sorted(c.replace("EligibleFor_", "") for c in classes if c.startswith("EligibleFor_")),
                "recommended": sorted(c.replace("RecommendedFor_", "") for c in classes if c.startswith("RecommendedFor_")),
                # Same results seen as inferred PROPERTY assertions
                "isEligibleFor_property": _names(ind.isEligibleFor),
                "hasRecommendedCourse_property": _names(ind.hasRecommendedCourse),
                "studied_in_departments": _names(ind.studiedInDepartment),
            }
        elif "AcademicProgram" in classes:
            res["programs"][ind.name] = {
                "title": ind.label[0] if ind.label else ind.name,
                "required": _names(ind.requiresCourse),
            }
        elif "AcademicAdvisor" in classes:
            res["advisors"][ind.name] = {
                "name": ind.studentName,
                "advises": _names(ind.advises),
                "AdvisorWithAtRiskStudents": "AdvisorWithAtRiskStudents" in classes,
            }
        elif "Course" in classes:
            res["courses"][ind.name] = {
                "code": ind.courseCode,
                "title": ind.courseTitle,
                "credits": ind.creditHours,
                "semester": ind.courseSemester,
                "department": ind.offeredByDepartment.name if ind.offeredByDepartment else None,
                "direct_prerequisites": _names(ind.hasPrerequisite),
                # owlready2 stores HermiT's NEW property values on the super-property; the direct
                # (asserted) links live on hasPrerequisite. Union = complete transitive chain.
                "all_prior_courses": _names(list(ind.hasPrerequisite) + list(ind.requiresPriorCourse)),
                "directly_unlocks": _names(ind.isPrerequisiteOf),
                "eventually_unlocks": _names(list(ind.isPrerequisiteOf) + list(ind.unlocksCourse)),
                "required_by": _names(ind.isRequiredBy),
                "AdvancedCourse": "AdvancedCourse" in classes,
                "GatewayCourse": "GatewayCourse" in classes,
                "CoreCourse": "CoreCourse" in classes,
            }
    return res


def reason(changes: dict | None = None, owl_file: Path = OWL_FILE) -> dict:
    """One-call API: load -> change facts -> HermiT -> inferred results."""
    world, onto = load_world(owl_file)
    apply_changes(onto, changes or {})
    try:
        run_reasoner(world)
    except owlready2.OwlReadyInconsistentOntologyError:
        return {"inconsistent": True, "students": {}, "courses": {}, "advisors": {}, "programs": {}}
    return extract_results(onto)


if __name__ == "__main__":
    import json
    print("Java:", JAVA)
    r = reason()
    for s, v in r["students"].items():
        print(f"{s:8} risk={v['status']['AcademicRisk']!s:5} grad={v['status']['GraduationCandidate']!s:5} "
              f"elig={v['eligible_for']} rec={v['recommended']}")
    print(json.dumps(r["advisors"], indent=1))
