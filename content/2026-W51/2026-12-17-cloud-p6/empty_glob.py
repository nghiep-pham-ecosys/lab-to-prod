"""A convention test that loops over a glob passes when the glob finds nothing. Toy example, written fresh.

It copies the shape of tests/test_conventions.py in process-sim-lab PR #18: glob the unit modules, add two fixed
modules (antoine, flowsheet), and assert each docstring has a "Source:" line. The guard test_modules_found asserts
at least 7 modules, as the real test does; at merge there were 8. Here the modules are strings in a dict with
made-up docstrings, so the script needs no files.

Three cases:
  1. right folder, "Sorce:" typo in cstr (the change the PR made by hand to see the test fail)
  2. wrong folder name, no typo, guard left out: the glob finds 0 units and the test is green
  3. wrong folder name, with the guard: the count fails

Run (Python 3.12, stdlib only):  python empty_glob.py
"""

import io
import unittest

UNITS = ["cstr", "pfr", "mixer", "splitter", "flash", "heat_exchanger"]
FIXED = ["antoine", "flowsheet"]


def modules(sorce_typo):
    docs = {f"units/{u}.py": f'"""{u} model (toy).\n\nSource: a textbook (toy)."""' for u in UNITS}
    docs.update({f"{m}.py": f'"""{m} (toy).\n\nSource: a textbook (toy)."""' for m in FIXED})
    if sorce_typo:
        docs["units/cstr.py"] = docs["units/cstr.py"].replace("Source:", "Sorce:")
    return docs


def make_case(folder, sorce_typo, guard):
    docs = modules(sorce_typo)

    def model_modules():
        units = [name for name in docs if name.startswith(folder + "/")]
        return units + [f"{m}.py" for m in FIXED]

    class Conventions(unittest.TestCase):
        def test_every_model_module_states_a_source(self):
            for name in model_modules():
                with self.subTest(module=name):
                    has = any(line.startswith("Source:") for line in docs[name].splitlines())
                    self.assertTrue(has, f"{name.split('/')[-1]}: no 'Source:' line in the module docstring")

        if guard:
            def test_modules_found(self):
                self.assertGreaterEqual(len(model_modules()), 7)

    return Conventions, len(model_modules())


for folder, typo, guard in [("units", True, True), ("unit", False, False), ("unit", False, True)]:
    case, found = make_case(folder, typo, guard)
    result = unittest.TextTestRunner(stream=io.StringIO()).run(unittest.defaultTestLoader.loadTestsFromTestCase(case))
    verdict = "OK" if result.wasSuccessful() else f"FAILED (failures={len(result.failures)})"
    print(f"folder={folder!r:8} typo={typo!s:5} guard={guard!s:5} modules checked={found}  {verdict}")
    for _, trace in result.failures:
        print("   ", trace.strip().splitlines()[-1])
