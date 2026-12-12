"""Run from BackEnd/:  python -m unittest tests.test_source_check -v"""
import unittest
from unittest import mock
from service.sourceCheck import check_source, adjust_tier, parse_source, extract_hosts, asks_for_sensitive


MATCH = mock.patch("service.sourceCheck.templateMatch.matches", return_value=(True, 0.9))


class SourceCheck(unittest.TestCase):
    """Rule logic. The wording check is switched on here; TemplateGate tests it for real."""

    def setUp(self):
        MATCH.start()
        self.addCleanup(MATCH.stop)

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
        self.assertEqual(check_source("go to g0cash-login.com")["status"], "spoofed")

    def test_punycode(self):
        self.assertEqual(check_source("visit https://xn--gcsh-abc.com")["status"], "spoofed")

    def test_free_mail_claims_brand(self):
        c = self.st("BDO notice: verify your account", "bdo.support@gmail.com")
        self.assertEqual(c["status"], "mismatch")
        self.assertIn("free_mail", c["flags"])
        self.assertEqual(adjust_tier("LOW", c)[0], "MEDIUM")
        self.assertEqual(adjust_tier("MEDIUM", c)[0], "HIGH")

    def test_shortener(self):
        c = check_source("Your parcel is held, pay at bit.ly/xyz")
        self.assertIn("shortened_link", c["flags"])
        self.assertEqual(adjust_tier("LOW", c)[0], "MEDIUM")

    def test_official_gov(self):
        c = self.st("SSS reminder, see https://www.sss.gov.ph", "SSS")
        self.assertEqual(c["status"], "verified")

    def test_gov_lookalike(self):
        self.assertEqual(check_source("pay at gov-ph-fines.top")["status"], "spoofed")

    def test_no_source_no_links(self):
        c = check_source("Lunch tayo mamaya?")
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

    @MATCH
    def test_microsoft_email_with_outlook_mention_is_verified(self, _m):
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

class RealEmailRegressions(unittest.TestCase):
    """Cases taken from real legit e-mails (UnionBank, Go Rewards) and from attacks on the fixes."""
    UB = "sf.noreply@ub.unionbankph.com"

    def test_zero_width_characters_do_not_hide_links(self):
        hosts = extract_hosts("visit www.\u200cunionbankph.\u200ccom/privacy now")
        self.assertIn("www.unionbankph.com", hosts)

    @MATCH
    def test_bank_quoting_regulator_with_social_footer_is_verified(self, _m):
        text = ("Never share your OTP. SSS and traffic fines texts are fake. See www.\u200cunionbankph.\u200ccom/privacy "
                "and https://www.bsp.gov.ph . Chat m.me/unionbankph or x.com/unionbankph")
        c = check_source(text, self.UB)
        self.assertEqual(c["status"], "verified")
        self.assertTrue(c["clears"])
        self.assertEqual(adjust_tier("HIGH", c), ("LOW", "lowered"))

    def test_only_enter_otp_if_you_initiated_is_not_a_request(self):
        self.assertFalse(asks_for_sensitive("Only enter an OTP if you personally initiated the request."))
        self.assertTrue(asks_for_sensitive("Please enter your OTP now."))

    def test_verified_sender_asking_for_otp_is_still_not_cleared(self):
        c = check_source("Please send your OTP to verify. facebook.com/unionbankph", self.UB)
        self.assertFalse(c["clears"])

    def test_social_link_does_not_hide_a_shortener_or_phishing_host(self):
        c = check_source("Update here http://bit.ly/abc123 and facebook.com/unionbankph", self.UB)
        self.assertNotEqual(c["status"], "verified")
        c = check_source("SSS update: claim at http://sss-claim.top/login and facebook.com/x", self.UB)
        self.assertEqual(c["status"], "spoofed")

    def test_free_mail_quoting_a_bank_is_still_a_mismatch(self):
        c = check_source("UnionBank notice: confirm your account, see www.bsp.gov.ph", "someone@gmail.com")
        self.assertEqual(c["status"], "mismatch")

    def test_go_rewards_sender_is_verified(self):
        c = check_source("Go Rewards terms updated. https://ablink.info.gorewards.com.ph/f/a/x", "marketing@news.gorewards.com.ph")
        self.assertEqual(c["status"], "verified")

    def test_percent_encoding_and_trailing_punctuation_do_not_make_fake_hosts(self):
        h = extract_hosts("see https://www.foodpanda.ph%3futm_source%3demail and (https://billease.ph) or %40concentrix.com")
        self.assertIn("www.foodpanda.ph", h)
        self.assertIn("billease.ph", h)
        self.assertNotIn("billease.ph)", h)
        self.assertFalse(any("%" in x for x in h))

    def test_own_domain_and_passing_mentions_are_not_mismatches(self):
        # An unlisted lender quoting GCash as a payment channel, linking to its own pages
        body = ("Your Acme Loan is due tomorrow. Pay on time to keep your limit. " * 8
                + "You can repay through GCash or Maya. https://pay.acmeloan.ph/repay")
        c = check_source(body, "reminder@mail.acmeloan.ph")
        self.assertEqual(c["status"], "unverified")
        # but a claim up front from an unlisted sender is still a mismatch
        c = check_source("GCash: your account is suspended, verify now at https://pay.acmeloan.ph/x", "reminder@mail.acmeloan.ph")
        self.assertEqual(c["status"], "mismatch")

    def test_maya_legacy_domain_is_official(self):
        c = check_source("Maya: payment received. https://receipts.paymaya.com/abc", "no-reply@maya.ph")
        self.assertEqual(c["status"], "verified")



class TemplateGate(unittest.TestCase):
    """A typed sender name is only a claim: the wording must also match their real messages."""

    HC_REAL = ("Your payment is due on DEC-10-2026. Pay P761 for Loan 123 to keep a good payment record. "
               "Visit Home Credit PH website or the Home Credit App.")

    def test_real_style_message_from_verified_sender_is_cleared(self):
        c = check_source("You paid P961.00 on OCT/17/26. Check your Home Credit App to see your latest account updates.", "Home Credit")
        self.assertTrue(c["template_match"])
        self.assertTrue(c["clears"])
        self.assertEqual(adjust_tier("HIGH", c), ("LOW", "lowered"))

    def test_real_style_payment_reminder_is_capped_not_cleared(self):
        c = check_source(self.HC_REAL, "Home Credit")
        self.assertTrue(c["template_match"])
        self.assertEqual(adjust_tier("HIGH", c), ("MEDIUM", "lowered"))

    def test_faked_sender_with_scam_wording_is_not_lowered(self):
        cases = [
            ("TNT", "FREE LOAD ALERT! Get P500 load instantly. Just click the link and enter your mobile number."),
            ("TNT", "You account has been flagged. Verify your TNT account information immediately to avoid suspension."),
            ("Home Credit", "Get instant cash with Home Credit! No requirements, no waiting time. Apply now!"),
            ("Home Credit", "FINAL NOTICE! Your account will be blacklisted unless you settle your outstanding balance today."),
            ("Home Credit", "Your loan application has been approved! Send your OTP to confirm the release of your money."),
        ]
        for sender, msg in cases:
            c = check_source(msg, sender)
            self.assertEqual(c["status"], "verified", msg)
            self.assertFalse(c["clears"], msg)
            self.assertIn("template_unknown", c["flags"], msg)
            for tier in ("LOW", "MEDIUM", "HIGH"):
                self.assertEqual(adjust_tier(tier, c), (tier, "none"), (msg, tier))

    def test_entity_without_reference_messages_is_never_cleared(self):
        c = check_source("Your statement is ready.", "BPI")
        self.assertFalse(c.get("clears"))

    def test_government_services_on_com_domains(self):
        """Some real agencies use non-.gov.ph domains (Virtual Pag-IBIG, PSA Serbilis)."""
        c = check_source("Track your loan at https://www.pagibigfundservices.com/virtualpagibig", "Pag-IBIG")
        self.assertEqual(c["status"], "verified")
        c = check_source("Request your PSA certificate at https://psaserbilis.com.ph")
        self.assertEqual(c["status"], "verified_link")
        # look-alikes of the same names are still caught
        c = check_source("Claim your refund at https://pagibigfund-services.com/claim", "Pag-IBIG")
        self.assertEqual(c["status"], "spoofed")
        c = check_source("Claim at https://pagibigfundservices.com.xyz/claim", "Pag-IBIG")
        self.assertEqual(c["status"], "spoofed")

    def test_bare_link_on_platform_is_capped_not_cleared(self):
        """A bare facebook.com link gives the model nothing to judge: High is capped at Medium."""
        for txt in ("facebook.com", "https://www.facebook.com/", "https://m.facebook.com/somepage"):
            c = check_source(txt)
            self.assertEqual(c["rule"], "E", txt)
            self.assertEqual(adjust_tier("HIGH", c), ("MEDIUM", "lowered"), txt)
            self.assertEqual(adjust_tier("MEDIUM", c), ("MEDIUM", "none"), txt)
            self.assertEqual(adjust_tier("LOW", c), ("LOW", "none"), txt)
        # a link inside a real sentence, a look-alike and a request for secrets are not affected
        c = check_source("Your account will be closed, verify now at https://facebook.com/verify and enter your password")
        self.assertNotEqual(c["rule"], "E")
        self.assertEqual(adjust_tier("HIGH", c), ("HIGH", "none"))
        c = check_source("facebook-login.verify.com")
        self.assertEqual(c["rule"], "A")
        self.assertEqual(adjust_tier("LOW", c), ("HIGH", "raised"))

    def test_panel_watsons_and_landers_messages(self):
        """The Watsons and Landers messages reported at the proposal defense are cleared only for their own sender."""
        vit = "Refill your vitamins & supplements! Enjoy 3% OFF on wellness essentials via click & collect. Fast, convenient, and budget friendly."
        land = "Dear Juan,\nLANDERS super crazy sale starts tomorrow November 25 shope thanks of 50%off and b1g1 deals plus daily Piso sale! Don't miss out!"
        self.assertTrue(check_source(vit, "Watsons")["clears"])
        self.assertTrue(check_source(land, "Landers")["clears"])
        self.assertFalse(check_source(land, "Watsons")["clears"])
        self.assertFalse(check_source(vit, "Landers")["clears"])
        self.assertFalse(check_source(vit + " Send your OTP to claim.", "Watsons")["clears"])


if __name__ == "__main__":
    unittest.main()