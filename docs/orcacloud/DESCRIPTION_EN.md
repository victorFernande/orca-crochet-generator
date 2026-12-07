# Orca Crochet Studio

Give your models a crochet-inspired finish inside OrcaSlicer. Import the active plate, choose one object and a surface, calculate Preview and Apply a copy. Your original stays in the project.

Three action buttons, a 0–100% intensity slider, surface picking by click or list, supported material colors retained and ten offline languages. Geometry processing runs locally.

In version 1.5.0, 0% preserves the original geometry, without refinement or vertex displacement. 100% keeps the previous organic Amigurumi-inspired finish, with a 2 mm yarn parameter and a 0.5 mm relief parameter. Intensity adjusts how pronounced the relief is; stitch size stays fixed.

After changing the intensity or surface, generate a new Preview and wait for it to finish before clicking Apply. The previous preview is invalidated and Apply is disabled. Moving the slider does not start calculation automatically.

The reported distortion when returning the model to the plate is a separate case. The intensity control does not establish that it has been fixed.

Requires OrcaSlicer with the Python SDK used by 2.5.1+, Python 3.12+ and NumPy 1.26+. The result is procedural geometric relief, not interwoven strands. Inspect slicing and filament assignments. The teddy is brand artwork; no example model is bundled.

MIT · By @VictorFernande

[Support this project](https://buymeacoffee.com/victorfernande)
