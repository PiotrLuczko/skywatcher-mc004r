import importlib.util
import unittest

HAS_KICAD = importlib.util.find_spec('pcbnew') is not None


@unittest.skipUnless(HAS_KICAD, 'pcbgen needs KiCad (pcbnew)')
class ClosePadRuleTest(unittest.TestCase):
    def setUp(self):
        import pcbgen
        self.rule = pcbgen.close_pads_rule(('JP5', 'C3'), 0.2)

    def test_the_rule_allows_close_pads_only_inside_the_named_parts(self):
        self.assertIn("(A.memberOfFootprint('JP5') && B.memberOfFootprint('JP5'))"
                      " || (A.memberOfFootprint('C3') && B.memberOfFootprint('C3'))", self.rule)

    def test_the_rule_sets_the_given_clearance(self):
        self.assertIn('(constraint clearance (min 0.2mm))', self.rule)


if __name__ == '__main__':
    unittest.main()
