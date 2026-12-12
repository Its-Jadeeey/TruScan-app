"""Run from BackEnd/:  python -m unittest tests.test_explain -v
Uses small stand-ins for the vectorizer and the SVM, so scikit-learn is not needed."""
import unittest
import numpy as np
from scipy import sparse
from service import explain

SAFE = {"safe", "not scam"}


class FakeVec:
    def get_feature_names_out(self):
        return np.array(["verifi", "otp", "lunch", "tomorrow", "url", "meet"])


class FakeModel:
    def __init__(self, coef, classes):
        self.coef_ = sparse.csr_matrix(np.array([coef]))
        self.classes_ = np.array(classes)


def feats(vals):
    return sparse.csr_matrix(np.array([vals], dtype=float))


class Explain(unittest.TestCase):
    # weights: scam words positive, everyday words negative (class 1 = scam)
    coef = [2.0, 3.0, -1.5, -0.5, 1.0, -2.0]

    def test_sign(self):
        self.assertEqual(explain.scam_sign(FakeModel(self.coef, [0, 1]), ["safe", "scam"], SAFE), 1.0)
        self.assertEqual(explain.scam_sign(FakeModel(self.coef, [0, 1]), ["scam", "safe"], SAFE), -1.0)
        self.assertIsNone(explain.scam_sign(FakeModel(self.coef, [0, 1, 2]), ["a", "b", "c"], SAFE))

    def test_parts_sum_to_decision_value_without_bias(self):
        m, x = FakeModel(self.coef, [0, 1]), feats([0.5, 0.4, 0, 0, 0.3, 0])
        parts = dict(explain.term_contributions(x, m, FakeVec(), 1.0))
        self.assertAlmostEqual(sum(parts.values()), 2.0 * .5 + 3.0 * .4 + 1.0 * .3)
        self.assertEqual(set(parts), {"verifi", "otp", "url"})

    def test_top_terms_scam_order(self):
        m, x = FakeModel(self.coef, [0, 1]), feats([0.5, 0.4, 0, 0, 0.3, 0])
        c = explain.term_contributions(x, m, FakeVec(), 1.0)
        self.assertEqual([t for t, _ in explain.top_terms(c, True)], ["otp", "verifi", "url"])

    def test_top_terms_safe_side(self):
        m, x = FakeModel(self.coef, [0, 1]), feats([0, 0, 0.6, 0.2, 0, 0.5])
        c = explain.term_contributions(x, m, FakeVec(), 1.0)
        self.assertEqual([t for t, _ in explain.top_terms(c, False)], ["meet", "lunch", "tomorrow"])
        self.assertEqual(explain.top_terms(c, True), [])

    def test_flipped_class_order(self):
        # scam is class 0: a positive weight now favours "safe", so the sign flips
        m, x = FakeModel([-2.0, -3.0, 1.5, 0.5, -1.0, 2.0], [0, 1]), feats([0.5, 0.4, 0, 0, 0, 0])
        c = explain.term_contributions(x, m, FakeVec(), -1.0)
        self.assertEqual([t for t, _ in explain.top_terms(c, True)], ["otp", "verifi"])


if __name__ == "__main__":
    unittest.main()