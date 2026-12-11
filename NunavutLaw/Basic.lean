/-! Core position-based structure and reference kernel for Nunavut law. -/
namespace NunavutLaw

inductive Language where
  | english
  | french
  deriving DecidableEq, Repr

/-- Instrument position, part/schedule context, and original designation. -/
structure Section where
  context : String
  label : String
  subdivisions : List String
  deriving DecidableEq, Repr

def Section.key (s : Section) : String := s.context ++ "|" ++ s.label

/-- `position` is checked by Lean against the matching target list. -/
structure Reference where
  site : String
  target : String
  position : Nat
  deriving DecidableEq, Repr

structure Instrument where
  slug : String
  title : String
  language : Language
  chapter : String
  sections : List Section
  internalRefs : List Reference
  externalRefs : List Reference
  deriving DecidableEq, Repr

def sectionKeys (i : Instrument) : List String := i.sections.map Section.key

def internalFaults (i : Instrument) : List (String × String) :=
  let targets := sectionKeys i
  i.internalRefs.filterMap fun r =>
    if targets[r.position]? == some r.target then none
    else some (r.site, r.target)

def externalFaults (chapters : List String) (i : Instrument) : List (String × String) :=
  i.externalRefs.filterMap fun r =>
    if chapters[r.position]? == some r.target then none
    else some (r.site, r.target)

end NunavutLaw
