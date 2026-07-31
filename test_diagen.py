import runpy
import unittest
from pathlib import Path


DIAGEN = runpy.run_path(Path(__file__).with_name("diagen"))


class DiagenTest(unittest.TestCase):
    def test_parse_and_render(self):
        nodes, edges = DIAGEN["parse"]("User -> API -> DB\nAPI -> Queue")
        self.assertEqual(nodes, ["User", "API", "DB", "Queue"])
        self.assertEqual(
            edges,
            [("User", "API", ""), ("API", "DB", ""), ("API", "Queue", "")],
        )
        svg = DIAGEN["render"](nodes, edges)
        self.assertIn("<svg", svg)
        self.assertIn(">Queue</text>", svg)

    def test_escapes_labels(self):
        svg = DIAGEN["render"](*DIAGEN["parse"]("A & B -> C"))
        self.assertIn("A &amp; B", svg)

    def test_branch_labels_decision_and_loop(self):
        text = """Start -> Valid?
Valid? -yes-> Save -> Done
Valid? -[not yet]-> Fix -> Valid?"""
        nodes, edges = DIAGEN["parse"](text)
        self.assertIn(("Valid?", "Save", "yes"), edges)
        self.assertIn(("Valid?", "Fix", "not yet"), edges)
        svg = DIAGEN["render"](nodes, edges)
        self.assertIn(">yes</text>", svg)
        self.assertIn(">not yet</text>", svg)
        self.assertIn(' Z" fill="#111827"', svg)

    def test_nodes_expand_to_fit_ascii_and_cjk_labels(self):
        width = DIAGEN["node_width"]
        self.assertGreater(width("Ask for another card"), width("Short"))
        self.assertGreater(width("處理付款申請程序"), width("Short"))
        svg = DIAGEN["render"](*DIAGEN["parse"]("Start -> Ask for another card"))
        self.assertIn(f'width="{width("Ask for another card")}"', svg)


if __name__ == "__main__":
    unittest.main()
