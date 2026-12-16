import unittest
import defusedxml.ElementTree as ET

import editor
import htmlumilo
import monato_common as mc


class SelfClosingTagTests(unittest.TestCase):
    def test_validator_accepts_self_closing_tags_without_closers(self):
        text = "<art><p>A<hs/>B<nl/>C<ss/></p></art>"
        self.assertEqual(mc.validate_tags(text), [])

    def test_validator_rejects_non_self_closing_void_tags(self):
        errors = mc.validate_tags("<art><p>A<hs></p></art>")
        self.assertEqual(len(errors), 1)
        self.assertIn("<hs/>", errors[0][1])

    def test_converter_renders_self_closing_tags(self):
        elem = ET.fromstring("<p>A<hs/>B<nl/>C<ss/>D</p>")
        self.assertEqual(
            htmlumilo.convert_element(elem),
            "<p>A—B<br>\nC_D</p>",
        )

    def test_editor_inserts_each_self_closing_tag(self):
        class FakeText:
            def __init__(self):
                self.inserted = []
                self.marks = []
                self.focused = False

            def insert(self, index, text):
                self.inserted.append((index, text))

            def mark_set(self, mark, index):
                self.marks.append((mark, index))

            def focus_set(self):
                self.focused = True

        tags = [tag for _label, tag, _acc, _seq in editor.SELF_CLOSING_TAG_MENU]
        self.assertEqual(tags, ["hs", "nl", "ss"])
        for tag in tags:
            with self.subTest(tag=tag):
                text = FakeText()
                app = type("FakeApp", (), {"text": text})()
                editor.App.wrap_tag(app, tag)
                self.assertEqual(text.inserted, [("insert", f"<{tag}/>")])
                self.assertEqual(text.marks, [("insert", "insert+5c")])
                self.assertTrue(text.focused)

    def test_templates_match_the_requested_markup(self):
        self.assertEqual(
            [key for _label, key in editor.TAG_TEMPLATE_MENU],
            ["tabelo", "intervjuo", "artikola_referenco"],
        )
        self.assertEqual(
            editor.TAG_TEMPLATES["intervjuo"],
            "<p><r><mm>Monato</mm>: Demando.</r></p>\n"
            "<p><mm>Intervjuito</mm>: Respondo.</p>",
        )
        self.assertEqual(
            editor.TAG_TEMPLATES["artikola_referenco"],
            "<mm>Monato</mm> 2017/02, p. 13<lig>2017/011111.php</lig>",
        )
        table = editor.TAG_TEMPLATES["tabelo"]
        self.assertTrue(table.startswith("<tab>\n<lin>\n"))
        self.assertEqual(table.count("<lin>"), 2)
        self.assertEqual(table.count("<td>"), 6)
        self.assertTrue(table.endswith("</tab>"))

    def test_template_inserts_as_one_undoable_operation(self):
        class FakeText:
            def __init__(self):
                self.inserted = []
                self.marks = []
                self.removed_tags = []
                self.separators = 0
                self.configurations = []
                self.focused = False

            def index(self, index):
                return "1.0"

            def tag_ranges(self, tag):
                return ()

            def edit_separator(self):
                self.separators += 1

            def configure(self, **kwargs):
                self.configurations.append(kwargs)

            def insert(self, index, text):
                self.inserted.append((index, text))

            def tag_remove(self, tag, start, end):
                self.removed_tags.append((tag, start, end))

            def mark_set(self, mark, index):
                self.marks.append((mark, index))

            def focus_set(self):
                self.focused = True

        class FakeApp:
            _undo_group = editor.App._undo_group

            def __init__(self):
                self.text = FakeText()
                self.highlight_scheduled = False

            def _schedule_highlight(self):
                self.highlight_scheduled = True

        app = FakeApp()
        template = editor.TAG_TEMPLATES["intervjuo"]
        editor.App.insert_template(app, template)

        self.assertEqual(app.text.inserted, [("1.0", template)])
        self.assertEqual(app.text.separators, 2)
        self.assertEqual(app.text.marks, [("insert", f"1.0+{len(template)}c")])
        self.assertTrue(app.text.focused)
        self.assertTrue(app.highlight_scheduled)


if __name__ == "__main__":
    unittest.main()
