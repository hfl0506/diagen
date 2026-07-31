import runpy
import subprocess
import tempfile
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
        self.assertIn(">Queue</tspan>", svg)
        self.assertIn(">DIAGEN</text>", svg)

    def test_escapes_labels(self):
        svg = DIAGEN["render"](*DIAGEN["parse"]("A & B -> C"))
        self.assertIn(">A &amp; B</tspan>", svg)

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

    def test_arrows_use_rounded_orthogonal_corners(self):
        path = DIAGEN["rounded_path"]([(0, 0), (50, 0), (50, 50), (100, 50)])
        self.assertEqual(
            path,
            "M 0 0 L 34 0 Q 50 0 50 16 L 50 34 Q 50 50 66 50 L 100 50",
        )

    def test_back_edges_get_separate_lanes(self):
        one_loop = DIAGEN["parse"]("Start -> A -> B\nB -retry-> A")
        two_loops = DIAGEN["parse"](
            "Start -> A -> B\nB -retry-> A\nB -cancel-> Start"
        )
        one_width = DIAGEN["positions"](*one_loop, "vertical")[1]
        two_width = DIAGEN["positions"](*two_loops, "vertical")[1]
        self.assertEqual(two_width - one_width, 28)
        svg = DIAGEN["render"](*two_loops, "vertical")
        self.assertIn(">retry</text>", svg)
        self.assertIn(">cancel</text>", svg)

    def test_self_loop_routes_around_its_node(self):
        graph = DIAGEN["parse"]("A -> A")
        for direction in ("horizontal", "vertical"):
            self.assertGreaterEqual(DIAGEN["render"](*graph, direction).count(" Q "), 3)

    def test_nodes_expand_to_fit_ascii_and_cjk_labels(self):
        width = DIAGEN["node_width"]
        self.assertGreater(width("Ask for another card"), width("Short"))
        self.assertGreater(width("處理付款申請程序"), width("Short"))
        svg = DIAGEN["render"](*DIAGEN["parse"]("Start -> Ask for another card"))
        self.assertIn(f'width="{width("Ask for another card")}"', svg)

    def test_long_node_labels_wrap_and_grow_taller(self):
        label = "A very long workflow step that cannot fit on one line"
        self.assertGreater(len(DIAGEN["label_lines"](label)), 1)
        self.assertGreater(DIAGEN["node_height"](label), 68)
        self.assertLessEqual(DIAGEN["node_width"](label), 280)
        svg = DIAGEN["render"](*DIAGEN["parse"](f"Start -> {label}"))
        self.assertGreater(svg.count("<tspan"), 2)

    def test_wrapped_nodes_do_not_overlap_in_horizontal_branches(self):
        long = "This branch has enough words to wrap onto several separate lines"
        nodes, edges = DIAGEN["parse"](f"Start -> Choice?\nChoice? -> {long}\nChoice? -> Short")
        coords, _, _ = DIAGEN["positions"](nodes, edges)
        distance = abs(coords[long][1] - coords["Short"][1])
        minimum = (DIAGEN["node_height"](long) + DIAGEN["node_height"]("Short")) / 2
        self.assertGreaterEqual(distance, minimum + 62)

    def test_group_prefix_creates_swimlanes_without_changing_node_labels(self):
        nodes, edges = DIAGEN["parse"](
            "Client::Browser -> Service::API -> Data::Database"
        )
        svg = DIAGEN["render"](nodes, edges)
        self.assertIn(">Client</text>", svg)
        self.assertIn(">Service</text>", svg)
        self.assertIn(">Browser</tspan>", svg)
        self.assertNotIn(">Client::Browser</tspan>", svg)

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

    def test_cli_can_remove_watermark(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory, "flow.svg")
            subprocess.run(
                [
                    Path(__file__).with_name("diagen"),
                    "Start -> Done",
                    "--no-preview",
                    "--no-watermark",
                    "-o",
                    output,
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertNotIn(">DIAGEN</text>", output.read_text())

    def test_watch_file_regenerates_changed_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory, "flow.txt")
            output = Path(directory, "flow.svg")
            source.write_text("Start -> Before")
            initial = DIAGEN["render"](*DIAGEN["parse"](source.read_text()))
            load = DIAGEN["watch_file"](source, output, "horizontal", initial)
            source.write_text("Start -> After")
            self.assertIn(">After</tspan>", load())
            self.assertEqual(load(), output.read_text())

    def test_watch_preview_polls_without_exposing_template_braces(self):
        page = DIAGEN["preview_page"](True)
        self.assertIn(b"setInterval", page)
        self.assertIn(b"body{display:grid", page)

    def test_cli_refuses_to_overwrite_its_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory, "flow.txt")
            source.write_text("Start -> Safe")
            result = subprocess.run(
                [
                    Path(__file__).with_name("diagen"),
                    source,
                    "--no-preview",
                    "-o",
                    source,
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(source.read_text(), "Start -> Safe")


if __name__ == "__main__":
    unittest.main()
