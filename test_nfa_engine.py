import unittest

from nfa_engine import (
    EPSILON,
    NFA,
    PRESETS,
    export_nfa_txt,
    parse_nfa_txt,
    regex_to_nfa,
)


class TestNFAEngine(unittest.TestCase):
    def test_epsilon_closure_with_cycles(self) -> None:
        nfa = NFA(
            states=["q0", "q1", "q2", "q3"],
            alphabet=["a"],
            start_state="q0",
            accept_states=["q3"],
            transitions={
                "q0": {EPSILON: ["q1"]},
                "q1": {EPSILON: ["q0", "q2"]},
                "q2": {"a": ["q3"]},
            },
        )
        self.assertEqual(nfa.epsilon_closure(["q0"]), {"q0", "q1", "q2"})
        self.assertTrue(nfa.accepts("a"))
        self.assertFalse(nfa.accepts(""))
        self.assertFalse(nfa.accepts("aa"))

    def test_simulate_steps(self) -> None:
        nfa = NFA(
            states=["q0", "q1", "q2"],
            alphabet=["0", "1"],
            start_state="q0",
            accept_states=["q2"],
            transitions={
                "q0": {"0": ["q0"], EPSILON: ["q1"]},
                "q1": {"1": ["q1", "q2"]},
            },
        )
        res = nfa.simulate("0011")
        self.assertTrue(res.accepted)
        self.assertEqual(len(res.steps), 5)
        self.assertEqual(res.steps[0].active_states, {"q0", "q1"})
        self.assertEqual(res.final_states, {"q1", "q2"})
        self.assertFalse(nfa.accepts("10"))

    def test_regex_to_nfa(self) -> None:
        nfa1 = regex_to_nfa("(a+b)*abb(a+b)*")
        self.assertTrue(nfa1.accepts("abb"))
        self.assertTrue(nfa1.accepts("aabba"))
        self.assertFalse(nfa1.accepts("aba"))
        self.assertFalse(nfa1.accepts(""))

        nfa2 = regex_to_nfa("(a*+b*)*")
        self.assertTrue(nfa2.accepts(""))
        self.assertTrue(nfa2.accepts("aaabbb"))
        self.assertTrue(nfa2.accepts("abab"))

        nfa3 = regex_to_nfa("ε|ab?")
        self.assertTrue(nfa3.accepts(""))
        self.assertTrue(nfa3.accepts("a"))
        self.assertTrue(nfa3.accepts("ab"))
        self.assertFalse(nfa3.accepts("abb"))

    def test_parse_and_export_nfa_txt(self) -> None:
        sample = """1 2 3 4 5 6 7 8
a b c
1
4
1
e 2 5
2
a 3
3
c 4
5
e 6 7
6
a 8
7
b 8
8
e 1"""
        nfa = parse_nfa_txt(sample)
        self.assertTrue(nfa.accepts("ac"))
        self.assertTrue(nfa.accepts("aac"))
        self.assertFalse(nfa.accepts("bc"))

        reparsed = parse_nfa_txt(export_nfa_txt(nfa))
        self.assertTrue(reparsed.accepts("abac"))

        with self.assertRaises(ValueError):
            parse_nfa_txt("1 2\na b")

    def test_presets(self) -> None:
        for preset in PRESETS:
            if preset["mode"] == "regex":
                nfa = regex_to_nfa(preset["regex"])
            else:
                nfa = NFA(**preset["nfa_config"])
            for text, expected in preset["sample_tests"]:
                self.assertEqual(
                    nfa.accepts(text),
                    expected,
                    f"Preset {preset['id']} failed for {text!r}",
                )


if __name__ == "__main__":
    unittest.main()
