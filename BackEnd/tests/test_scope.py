"""Run from BackEnd/:  python -m unittest tests.test_scope -v"""
import unittest
from service.scope import detect, SCOPE_CATEGORIES
from service.sourceCheck import check_source


def scope_of(text, sender=None):
    return detect(text, sender, check_source(text, sender))


class ScopeTests(unittest.TestCase):
    def test_sixteen_categories_each_with_subcategories(self):
        self.assertEqual(len(SCOPE_CATEGORIES), 16)
        from service.scope import SUBCATEGORIES
        self.assertEqual(set(SUBCATEGORIES), set(SCOPE_CATEGORIES))

    def test_each_category_has_an_in_scope_example(self):
        cases = {
            "financial": "Your GCash account will be suspended. Verify now.",
            "government": "SSS: your contribution is unpaid, settle today",
            "delivery": "J&T Express: your parcel is held, pay the redelivery fee",
            "job": "We are hiring! Work from home, daily income P1500",
            "lottery": "Congratulations! You won in the PCSO raffle",
            "gambling": "Deposit bonus at our online casino, play and win big at BingoPlus",
            "shopping": "Shopee: your order refund is ready",
            "investment": "Invest in crypto and double your money",
            "phishing": "Please log in to verify your account",
            "romance": "My love, I miss you, I sent you a gift package",
            "impersonation": "Hi, this is your boss, new number, paki-send P5000",
            "loan": "Your loan is approved, settle your overdue balance",
            "travel": "Your hotel booking is cancelled, confirm the reservation",
            "simswap": "Your SIM will be deactivated, SIM registration needed",
            "charity": "Please donate to the typhoon relief fund",
        }
        for cid, text in cases.items():
            r = detect(text)
            self.assertTrue(r["in_scope"], (cid, text))
            self.assertIn(cid, r["categories"], (cid, text))

    def test_outside_scope_examples(self):
        for text in [
            "Kumusta ka na? Punta ka Bacolod this weekend?",
            "Medicare open enrollment: save $29/mo on auto insurance",
            "Happy birthday sis! Sana ma-celebrate mo ng maayos kasama ang pamilya natin.",
            "https://www.example.com/",
        ]:
            self.assertFalse(scope_of(text)["in_scope"], text)

    def test_limited_coverage_flag(self):
        self.assertTrue(detect("Please donate to the typhoon relief fund")["limited"])
        self.assertFalse(detect("Your GCash account will be suspended")["limited"])

    def test_leetspeak_wording_is_read(self):
        self.assertTrue(detect("B0ss pan@lunin kita sa pinata w1n 15k")["in_scope"])

    def test_short_names_need_exact_capitals(self):
        self.assertFalse(detect("her tm ups")["in_scope"])
        self.assertTrue(detect("Your SSS payment is due")["in_scope"])

    def test_recognised_sender_or_lookalike_link_is_in_scope(self):
        self.assertTrue(scope_of("Hello there", "GCash")["in_scope"])
        self.assertTrue(scope_of("see https://gcash-verify.xyz")["in_scope"])
        self.assertTrue(scope_of("https://bit.ly/abc123")["in_scope"])


if __name__ == "__main__":
    unittest.main()