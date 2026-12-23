# Starting values for sizes nobody gave

Usual shop practice, for a first version. The maker's own rules come first; say in the message which of these you assumed.

**3D printing (FDM)**: walls 2 mm or more, never under 1.2; floors 1.6+. Gap between parts that slide 0.3 mm a side, that are pushed together 0.15-0.2. Holes come out small: add 0.2-0.3. Up to 45° leaning prints without support; bridge under 10 mm. Screw straight into plastic: M3 hole 2.5, boss Ø7-8, depth 2.5 × the screw's diameter; for parts opened often use heat-set nuts and the nut maker's hole size. Choose the print face so that loads do not pull the layers apart, and mark it. PLA softens near 55-60 °C (car, sun), PETG near 80 °C, ABS near 100 °C.

**A part larger than the print bed** (`d.check(bed=(220, 220, 250))` says so): first try turning it upright or diagonally. Otherwise split it where the load is small and the seam is hidden: across a rib or a step, never through a screw hole, a snap or the middle of a shelf's span. Model it as two parts. Halves that are glued: a flat joint with two dowels Ø4-6 (holes 0.2 larger, 10 deep on each side) or a tongue 1/3 of the thickness with 0.15-0.2 play a side. Halves that come apart: an overlap of 15-20 mm with M3-M4 screws and heat-set nuts, or dovetail keys with 0.2 play. Print both halves with the seam upright so that the faces meet cleanly, give each half its own print face, and put the assembly order and the glue or screws in the notes.

**Electronics enclosures**: 1 mm around the board, 4-6 mm under it, look up the connectors' plug size and not only the socket. Lid lip 1.5-2 mm deep with 0.3 mm play. Leave out nothing that has to come out again: cable bend, screwdriver, antenna away from metal. An IP rating needs a gasket and a test; do not claim one.

**Machined parts**: inside corners get a radius of at least a third of the depth (sharp ones cannot be milled). Thread depth 1.5 × diameter in steel, 2 × in aluminium; drill 3-4 threads deeper. Edges C0.3-C0.5. Fits: H7 with h6 slides, H7 with p6 is pressed; a bearing's outer ring in a still housing H7, its shaft by the bearing maker's table. Give tight tolerances only to surfaces that mate: every one costs money.

**Sheet metal**: inner bend radius = thickness (stainless and hard aluminium more). A hole's edge stays 2 × thickness + radius away from a bend line. Shortest wall about 4 × thickness. Holes not smaller than the thickness. K 0.44 is only a start: ask the bender for K or the bend deduction, and test one piece. M3-M5 threads in sheet under 2 mm need a clinch nut or an extruded hole. Zinc-plated sheet is welded before plating.

**Injection moulding**: one wall thickness, 1.5-3 mm; ribs 50-60 % of it, not higher than 3 × the wall; draft 1° outside, 0.5° at least on ribs and bosses, more on textured faces; radius at every inside corner. Snap hook: strain at the root = 1.5 × thickness × deflection / length²; compare with the material's data sheet.

**Welded frames**: cut list with whole millimetres, square cuts before mitres, a full weld only where it is needed. Hollow sections that are hot-dip galvanized need vent holes. Say where the bead must be ground flush. Levelling feet or slots take up the floor's error.

**Wood and boards**: measure the board, 15 mm plywood is often 14.5. Slots 0.2-0.3 mm wider than the board. A router leaves its own radius in inside corners: make the slot a little longer or add dog-bones. Grain runs along the longer load-carrying side. Shelves over about 800 mm in 15-18 mm board sag: add a rail or go thicker.

**Pipes and flanges**: outside diameter, bolt circle, number and size of holes are measured or taken from the piping specification together; one of them alone does not identify the standard. Do not name a pressure class.

**Measuring an old part**: three readings per size with calipers, take the largest for shafts and the smallest for holes; measure the mating part too; photograph it next to a ruler. A worn or shrunken part is smaller than the original drawing said.

**Before you hand over**: can every screw be reached with a tool, can the part be put in in that order, does anything rub through the whole movement, does the sheet show every size once, would a stranger know the material, the finish, the quantity and which side is up.
