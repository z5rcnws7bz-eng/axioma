/-- Essential edges of a three-variable truth table. Coordinates are low bit first. -/
def f : List Nat := [0, 3, 4, 7, 2, 1, 6, 5]
def g : List Nat := [0, 7, 4, 3, 2, 5, 6, 1]
def states : List Nat := List.range 8
def coords : List Nat := List.range 3
def edge (t : List Nat) (i j : Nat) : Bool :=
  states.any fun x =>
    (t[x]!).testBit j != (t[x ^^^ (2 ^ i)]!).testBit j
def arcCount (t : List Nat) : Nat :=
  (coords.flatMap fun i => coords.filter fun j => edge t i j).length

theorem differentArcCounts : arcCount f = 4 ∧ arcCount g = 5 := by decide

def squared (t : List Nat) (x : Nat) : Nat := t[t[x]!]!
theorem twoStepDifference : squared f 1 = 7 ∧ squared g 1 = 1 := by decide

#print axioms differentArcCounts
#print axioms twoStepDifference

/-- Exact exponentiated entropy computed from the multiplicities of an equally weighted table. -/
def entropyRatio (z : List Nat) : Nat × Nat :=
  (z.length ^ z.length, (z.eraseDups.map fun v =>
    let count := (z.filter fun u => u == v).length
    count ^ count).foldl (· * ·) 1)

def mulRatio (a b : Nat × Nat) : Nat × Nat := (a.1 * b.1, a.2 * b.2)
def divRatio (a b : Nat × Nat) : Nat × Nat := (a.1 * b.2, a.2 * b.1)
def sameRatio (a b : Nat × Nat) : Bool := a.1 * b.2 == a.2 * b.1
def joint (a b : List Nat) : List Nat := List.zipWith (fun x y => 8 * x + y) a b
def miRatio (a b : List Nat) : Nat × Nat :=
  divRatio (mulRatio (entropyRatio a) (entropyRatio b)) (entropyRatio (joint a b))
def projection (z : List Nat) (k : Nat) : List Nat := z.map (fun x => x &&& k)
def encodedCut (t : List Nat) (a : Nat) : List (Nat × Nat) :=
  let b := 7 - a
  let xa := projection states a
  let xb := projection states b
  let ya := projection t a
  let yb := projection t b
  [miRatio ya yb, miRatio xa yb, divRatio (entropyRatio (joint yb xb)) (entropyRatio xb)]
def cutMatches (a : Nat) : Bool := (List.zipWith sameRatio (encodedCut f a) (encodedCut g a)).all id

theorem sameEncodedCuts : ([1,2,3,4,5,6] : List Nat).all cutMatches = true := by decide
theorem differentFixedCounts :
    (states.filter (fun x => f[x]! == x)).length = 2 ∧
    (states.filter (fun x => g[x]! == x)).length = 4 := by decide
#print axioms sameEncodedCuts
#print axioms differentFixedCounts

def p : List Nat := [0,2,6,5,3,4,1,7]
def q : List Nat := [0,2,7,4,5,3,6,1]
def compose (left right : List Nat) : List Nat := right.map (fun x => left[x]!)
def equalCuts (left right : List Nat) : Bool :=
  ([1,2,3,4,5,6] : List Nat).all fun a =>
    (List.zipWith sameRatio (encodedCut left a) (encodedCut right a)).all id
theorem periodThree :
    compose p (compose p p) = states ∧ compose q (compose q q) = states := by decide
theorem allLagGraphWitness :
    equalCuts p q = true ∧ equalCuts (compose p p) (compose q q) = true ∧
    arcCount p = 9 ∧ arcCount q = 8 := by decide
#print axioms periodThree
#print axioms allLagGraphWitness

/-- The antipodal involutions on the four-dimensional cube. -/
def u : List Nat := [15,1,2,3,4,5,6,7,8,9,10,11,12,13,14,0]
def v : List Nat := [0,14,13,12,11,10,9,8,7,6,5,4,3,2,1,15]
def states4 : List Nat := List.range 16
def joint4 (a b : List Nat) : List Nat := List.zipWith (fun x y => 16 * x + y) a b
def info4 (a b : List Nat) : Nat × Nat :=
  divRatio (mulRatio (entropyRatio a) (entropyRatio b)) (entropyRatio (joint4 a b))
def cut4 (t : List Nat) (a : Nat) : List (Nat × Nat) :=
  let b := 15 - a
  let xa := projection states4 a
  let xb := projection states4 b
  let ya := projection t a
  let yb := projection t b
  [info4 ya yb, info4 xa yb, divRatio (entropyRatio (joint4 yb xb)) (entropyRatio xb)]
def fullEssential4 (t : List Nat) : Bool :=
  (List.range 4).all fun i => (List.range 4).all fun j =>
    states4.any fun x => (t[x]!).testBit j != (t[x ^^^ (2 ^ i)]!).testBit j

theorem antipodalPeriodTwo : compose u u = states4 ∧ compose v v = states4 := by decide
theorem antipodalCutEquality :
    ((List.range 14).map (· + 1)).all (fun a =>
      (List.zipWith sameRatio (cut4 u a) (cut4 v a)).all id) = true := by decide
theorem antipodalGraphsAndFixedPoints :
    fullEssential4 u = true ∧ fullEssential4 v = true ∧
    (states4.filter (fun x => u[x]! == x)).length = 14 ∧
    (states4.filter (fun x => v[x]! == x)).length = 2 := by decide

#print axioms antipodalPeriodTwo
#print axioms antipodalCutEquality
#print axioms antipodalGraphsAndFixedPoints
