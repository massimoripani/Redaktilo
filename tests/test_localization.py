import ast
import glob
import json
import os
import unittest


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _source_strings():
    strings = set()

    for pattern in ("*.py", "kromprogramoj/*.py"):
        for filename in glob.glob(os.path.join(ROOT, pattern)):
            with open(filename, encoding="utf-8") as source:
                tree = ast.parse(source.read(), filename=filename)

            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    is_tr_call = (
                        isinstance(node.func, ast.Name) and node.func.id == "tr"
                    ) or (
                        isinstance(node.func, ast.Attribute)
                        and node.func.attr == "tr"
                    )
                    if (
                        is_tr_call
                        and node.args
                        and isinstance(node.args[0], ast.Constant)
                        and isinstance(node.args[0].value, str)
                    ):
                        strings.add(node.args[0].value)

                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if (
                            isinstance(target, ast.Name)
                            and target.id in ("CATEGORY", "NAME")
                            and isinstance(node.value, ast.Constant)
                            and isinstance(node.value.value, str)
                        ):
                            strings.add(node.value.value)

                    if any(
                        isinstance(target, ast.Name) and target.id == "ACTIONS"
                        for target in node.targets
                    ):
                        try:
                            actions = ast.literal_eval(node.value)
                        except (ValueError, TypeError):
                            continue
                        for action in actions:
                            if (
                                isinstance(action, (tuple, list))
                                and action
                                and isinstance(action[0], str)
                            ):
                                strings.add(action[0])

    return strings


class LocalizationTests(unittest.TestCase):
    def test_language_packs_contain_source_menu_strings(self):
        source_strings = _source_strings()
        language_dir = os.path.join(ROOT, "lingvoj")

        for filename in sorted(glob.glob(os.path.join(language_dir, "*.json"))):
            if os.path.basename(filename).count(".") != 1:
                continue
            with open(filename, encoding="utf-8") as language_file:
                data = json.load(language_file)
            keys = set(data.get("ĉenoj", {}))
            missing = sorted(source_strings - keys)
            with self.subTest(language=os.path.basename(filename)):
                self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
