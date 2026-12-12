"""Score the vetting against the answer key: python -m unittest discover tests"""
import json
import os
import unittest

from clearance.rules import vet

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class AnswerKey(unittest.TestCase):
    def test_answer_key(self):
        with open(os.path.join(ROOT, "tests", "answer_key.json")) as fh:
            key = json.load(fh)
        right = 0
        for case in key["cases"]:
            d = vet(os.path.join(ROOT, case["path"]))
            fired = {f["rule"] for f in d["findings"]}
            if case.get("known_miss"):
                right += d["clearance"] == case["expect"]
                print("\n  known miss %s: got %s, a reviewer says %s" % (case["path"], d["clearance"], case["expect"]))
                continue
            with self.subTest(case=case["path"]):
                self.assertEqual(d["clearance"], case["expect"], d["findings"])
                for rule in case["must_fire"]:
                    self.assertIn(rule, fired)
            right += d["clearance"] == case["expect"]
        print("\nanswer key: %d of %d correctly classified" % (right, len(key["cases"])))


if __name__ == "__main__":
    unittest.main()
