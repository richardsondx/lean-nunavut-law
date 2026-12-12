-- Generated shard fr-66.lean by tools/generate.py. Do not edit by hand.
import NunavutLaw.Basic
import NunavutLaw.Index

set_option maxRecDepth 8192
set_option maxHeartbeats 0

namespace NunavutLaw.Gen

def instr_fr_397 : Instrument := { slug := "nursing-professions-regulations", title := "Loi sur les Professions Infirmières R-003-2024", language := Language.french, chapter := "R-003-20", sections := [{ context := "body", label := "1", subdivisions := ["(1)", "(1)(a)", "(1)(b)", "(2)", "(2)(a)", "(2)(b)", "(2)(b)(i)", "(2)(b)(ii)", "(2)(c)", "(2)(c)(i)", "(2)(c)(ii)", "(2)(c)(iii)", "(3)", "(4)"] }, { context := "body", label := "2", subdivisions := [] }, { context := "body", label := "3", subdivisions := ["(a)", "(b)"] }, { context := "body", label := "4", subdivisions := ["(a)", "(a)(i)", "(a)(ii)", "(a)(iii)", "(a)(iv)", "(b)", "(b)(i)", "(b)(ii)", "(b)(iii)", "(2)", "(3)", "(4)", "(5)", "(6)", "(7)", "(8)", "(9)", "(9)(a)", "(9)(b)"] }, { context := "body", label := "5", subdivisions := ["(a)", "(b)", "(c)", "(d)"] }, { context := "body", label := "6", subdivisions := [] }, { context := "body", label := "7", subdivisions := ["(a)", "(b)"] }, { context := "body", label := "8", subdivisions := ["(a)", "(b)"] }, { context := "body", label := "9", subdivisions := [] }, { context := "body", label := "10", subdivisions := [] }, { context := "body", label := "11", subdivisions := ["(a)", "(b)", "(c)"] }, { context := "body", label := "12", subdivisions := ["(a)", "(b)"] }, { context := "body", label := "13", subdivisions := ["(a)", "(b)"] }, { context := "body", label := "14", subdivisions := ["(2)", "(2)(a)", "(2)(b)", "(3)"] }, { context := "body", label := "15", subdivisions := [] }, { context := "body", label := "16", subdivisions := [] }], internalRefs := [{ site := "body:1", target := "body|1", position := 0 }, { site := "body:1", target := "body|1", position := 0 }, { site := "body:4", target := "body|4", position := 3 }], externalRefs := [{ site := "body:2", target := "R-085-95", position := 1 }, { site := "body:4", target := "R-085-95", position := 1 }, { site := "body:5", target := "R-085-95", position := 1 }, { site := "body:6", target := "R-085-95", position := 1 }, { site := "body:9", target := "R-085-95", position := 1 }, { site := "body:12", target := "R-085-95", position := 1 }, { site := "body:13", target := "R-085-95", position := 1 }, { site := "body:14", target := "R-085-95", position := 1 }] }
theorem instr_fr_397_internal : internalFaults instr_fr_397 = [] := by decide
theorem instr_fr_397_external : externalFaults chaptersFR instr_fr_397 = [] := by decide

def instr_fr_398 : Instrument := { slug := "occupation-designation-order-consolidation", title := "Loi sur L'apprentissage et la Qualification Professionnelle des", language := Language.french, chapter := "R-026-96", sections := [{ context := "body", label := "1", subdivisions := [] }], internalRefs := [], externalRefs := [] }
theorem instr_fr_398_internal : internalFaults instr_fr_398 = [] := by decide
theorem instr_fr_398_external : externalFaults chaptersFR instr_fr_398 = [] := by decide

end NunavutLaw.Gen
