import runpy
import subprocess
import unittest
from pathlib import Path


DIAGEN = runpy.run_path(Path(__file__).with_name("diagen"))


class DiagenTest(unittest.TestCase):
    def test_parse_and_render(self):
        nodes, edges = DIAGEN["parse"]("User -> API -> DB\nAPI -> Queue")
        self.assertEqual(nodes, ["User", "API", "DB", "Queue"])
        self.assertEqual(
            edges,
            [
                ("User", "API", "", False),
                ("API", "DB", "", False),
                ("API", "Queue", "", False),
            ],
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
        self.assertIn(("Valid?", "Save", "yes", False), edges)
        self.assertIn(("Valid?", "Fix", "not yet", False), edges)
        svg = DIAGEN["render"](nodes, edges)
        self.assertIn(">yes</text>", svg)
        self.assertIn(">not yet</text>", svg)
        self.assertIn(' Z" fill="#FFFFFF"', svg)

    def test_dotted_arrow(self):
        nodes, edges = DIAGEN["parse"]("Producer -.-> Consumer")
        self.assertEqual(edges, [("Producer", "Consumer", "", True)])
        self.assertIn('stroke-dasharray="2 9"', DIAGEN["render"](nodes, edges))

    def test_nodes_expand_to_fit_ascii_and_cjk_labels(self):
        width = DIAGEN["node_width"]
        self.assertGreater(width("Ask for another card"), width("Short"))
        self.assertGreater(width("處理付款申請程序"), width("Short"))
        svg = DIAGEN["render"](*DIAGEN["parse"]("Start -> Ask for another card"))
        self.assertIn(f'width="{width("Ask for another card")}"', svg)

    def test_vertical_layout_stacks_layers_and_spreads_branches(self):
        nodes, edges = DIAGEN["parse"](
            "Start -> Valid?\nValid? -yes-> Save\nValid? -no-> Fix"
        )
        coords, _, _ = DIAGEN["positions"](nodes, edges, "vertical")
        self.assertLess(coords["Start"][1], coords["Valid?"][1])
        self.assertEqual(coords["Save"][1], coords["Fix"][1])
        self.assertNotEqual(coords["Save"][0], coords["Fix"][0])
        self.assertIn("<svg", DIAGEN["render"](nodes, edges, "vertical"))

    def test_examples_render(self):
        for path in Path(__file__).parent.joinpath("examples").glob("*.txt"):
            nodes, edges = DIAGEN["parse"](path.read_text())
            self.assertIn("<svg", DIAGEN["render"](nodes, edges))

    def test_installer_shell_syntax(self):
        subprocess.run(
            ["sh", "-n", Path(__file__).with_name("install.sh")], check=True
        )


if __name__ == "__main__":
    unittest.main()
