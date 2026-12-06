"""Run from BackEnd/:  python -m unittest tests.test_source_check -v"""
import unittest
from service.sourceCheck import check_source, adjust_tier, parse_source, extract_hosts


class SourceCheck(unittest.TestCase):
    def st(self, text, src=None):
        return check_source(text, src)

    def test_parse(self):
        self.assertEqual(parse_source("")["kind"], "none")
        self.assertEqual(parse_source("a@gmail.com")["kind"], "email")
        self.assertEqual(parse_source("+63 917 123 4567")["kind"], "phone")
        self.assertEqual(parse_source("GCash")["kind"], "sender_id")
        self.assertEqual(parse_source("https://gcash.com/x")["domain"], "gcash.com")

    def test_hosts_skip_email_domain(self):
        self.assertEqual(extract_hosts("write to help@gcash.com"), [])
        self.assertIn("bit.ly", extract_hosts("click bit.ly/abc"))
        self.assertIn("www.gcash.com", extract_hosts("visit https://www.gcash.com/help"))

    def test_verified_sender_and_link(self):
        c = self.st("GCash: your cash-in is posted. See https://www.gcash.com", "GCash")
        self.assertEqual(c["status"], "verified")
        self.assertEqual(adjust_tier("HIGH", c), ("LOW", "lowered"))
        self.assertEqual(adjust_tier("MEDIUM", c), ("LOW", "lowered"))
        self.assertEqual(adjust_tier("LOW", c), ("LOW", "none"))

    def test_verified_promo_no_links_is_low(self):
        c = self.st("Congratulations! You've won Cash credits from the Cash Merry G Shake It promo! Head over to the GCash app to claim.", "GCash")
        self.assertEqual(c["status"], "verified")
        self.assertEqual(adjust_tier("HIGH", c), ("LOW", "lowered"))

    def test_verified_but_asks_otp_is_capped(self):
        for msg in ["GCash: send your OTP to claim your prize", "GCash: reply YES to confirm", "GCash: pay a fee of P500 to release your prize"]:
            c = self.st(msg, "GCash")
            self.assertIn("sensitive_request", c["flags"], msg)
            self.assertEqual(adjust_tier("HIGH", c), ("MEDIUM", "lowered"), msg)
            self.assertEqual(adjust_tier("LOW", c), ("LOW", "none"), msg)

    def test_do_not_share_otp_is_a_warning(self):
        c = self.st("GCash: Your OTP is 123456. Do not share your OTP with anyone.", "GCash")
        self.assertNotIn("sensitive_request", c["flags"])
        self.assertEqual(adjust_tier("HIGH", c)[0], "LOW")

    def test_verified_sender_with_unofficial_link_not_cleared(self):
        c = self.st("GCash: claim at promo-site.top", "GCash")
        self.assertNotEqual(c["status"], "verified")

    def test_lookalike_forced_high(self):
        for t in ["Claim at gcash-verify.xyz", "login g-cash.top now", "https://gcash.com.verify-now.xyz/a", "open gcash.co"]:
            c = self.st(t)
            self.assertEqual(c["status"], "spoofed", t)
            self.assertEqual(adjust_tier("LOW", c)[0], "HIGH", t)

    def test_leet_lookalike(self):
        self.assertEqual(self.st("go to g0cash-login.com")["status"], "spoofed")

    def test_punycode(self):
        self.assertEqual(self.st("visit https://xn--gcsh-abc.com")["status"], "spoofed")

    def test_free_mail_claims_brand(self):
        c = self.st("BDO notice: verify your account", "bdo.support@gmail.com")
        self.assertEqual(c["status"], "mismatch")
        self.assertIn("free_mail", c["flags"])
        self.assertEqual(adjust_tier("LOW", c)[0], "MEDIUM")
        self.assertEqual(adjust_tier("MEDIUM", c)[0], "HIGH")

    def test_shortener(self):
        c = self.st("Your parcel is held, pay at bit.ly/xyz")
        self.assertIn("shortened_link", c["flags"])
        self.assertEqual(adjust_tier("LOW", c)[0], "MEDIUM")

    def test_official_gov(self):
        c = self.st("SSS reminder, see https://www.sss.gov.ph", "SSS")
        self.assertEqual(c["status"], "verified")

    def test_gov_lookalike(self):
        self.assertEqual(self.st("pay at gov-ph-fines.top")["status"], "spoofed")

    def test_no_source_no_links(self):
        c = self.st("Lunch tayo mamaya?")
        self.assertEqual(c["rule"], "D")
        self.assertEqual(adjust_tier("MEDIUM", c), ("MEDIUM", "none"))

    def test_unknown_sender_not_penalised(self):
        c = self.st("Hi, are we meeting at 5?", "+639171234567")
        self.assertEqual(c["rule"], "D")
        self.assertEqual(c["status"], "unverified")

    def test_brand_word_in_normal_text(self):
        c = self.st("I went to the bir office today", None)
        self.assertEqual(c["rule"], "D")


class RealWorldCases(unittest.TestCase):
    MS = ("Go to your OneDrive | View in browser. Your account is over its storage limit. You can no longer send and receive "
          "emails from Outlook.com. Go to your Outlook.com storage settings. Upgrade your Microsoft 365 plan.")

    def test_microsoft_email_with_outlook_mention_is_verified(self):
        c = check_source(self.MS, "Microsoft@infomail.microsoft.com")
        self.assertEqual(c["status"], "verified")
        self.assertEqual(adjust_tier("HIGH", c)[0], "LOW")
        self.assertIn("E-mail addresses can be forged", c["caution_en"])

    def test_outlook_address_cannot_verify_microsoft(self):
        c = check_source(self.MS, "microsoft@outlook.com")
        self.assertNotEqual(c["status"], "verified")

    def test_palawan_sender_id(self):
        c = check_source("Your padala is ready for pick-up.", "PALAWAN_Exp")
        self.assertEqual(c["status"], "verified")

    def test_palawan_province_is_not_a_brand(self):
        c = check_source("Let's go to Palawan next month! visitpalawan.com", None)
        self.assertEqual(c["rule"], "D")

    def test_palawan_lookalike(self):
        self.assertEqual(check_source("claim at palawan-express-claim.top")["status"], "spoofed")

    def test_gcash_text_from_a_mobile_number_is_flagged(self):
        c = check_source("Congratulations! You won from the GCash promo. Claim in the GCash app.", "+639171234567")
        self.assertEqual(c["status"], "mismatch")
        self.assertEqual(adjust_tier("LOW", c)[0], "MEDIUM")


class LinkCases(unittest.TestCase):
    def test_bare_official_link_is_low(self):
        for u in ["https://www.gcash.com", "https://www.sss.gov.ph/login", "www.cebupacificair.com", "lazada.com.ph/products"]:
            c = check_source(u)
            self.assertEqual(c["status"], "verified_link", u)
            self.assertEqual(adjust_tier("HIGH", c)[0], "LOW", u)

    def test_official_link_inside_prose_is_only_capped(self):
        c = check_source("Congratulations you won! Claim your prize here https://www.gcash.com/promo")
        self.assertEqual(c["status"], "verified_link")
        self.assertEqual(adjust_tier("HIGH", c)[0], "MEDIUM")
        self.assertEqual(adjust_tier("LOW", c)[0], "LOW")

    def test_user_content_domains_never_clear(self):
        for u in ["https://www.facebook.com/somepage", "https://docs.google.com/forms/abc", "https://onedrive.com/share/x"]:
            c = check_source(u)
            self.assertNotEqual(c["status"], "verified_link", u)
            self.assertEqual(adjust_tier("MEDIUM", c)[0], "MEDIUM", u)

    def test_official_link_with_ask_not_cleared(self):
        c = check_source("Send your OTP at https://www.gcash.com/verify")
        self.assertNotEqual(c["status"], "verified_link")

    def test_shortener_and_lookalike_still_flagged(self):
        self.assertEqual(adjust_tier("LOW", check_source("bit.ly/abc"))[0], "MEDIUM")
        self.assertEqual(check_source("https://sss.gov.ph.fakesite.com/login")["status"], "spoofed")
        self.assertEqual(check_source("gcash.com.verify-now.xyz")["status"], "spoofed")

    def test_new_entities(self):
        self.assertEqual(check_source("https://www.cebupacificair.com/booking")["status"], "verified_link")
        self.assertEqual(check_source("https://www.redcross.org.ph/donate")["status"], "verified_link")
        self.assertEqual(check_source("redcross-donate.top")["status"], "spoofed")
        self.assertEqual(check_source("Planning a booking next week")["rule"], "D")


if __name__ == "__main__":
    unittest.main()