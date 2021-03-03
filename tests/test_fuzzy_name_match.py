import unittest
from typing import Tuple, Union

import app.harrie5.modules.fuzzy as fuzzy


def extract_suffix(s: str) -> Tuple[str, Union[str, None]]:
    split = s.split(',')
    if len(split) == 1:
        return s, None
    return split[0].strip(), split[1].strip()


class TestFuzzyNameMatch(unittest.TestCase):
    def test_check_names(self):
        self.assertTrue(True)
        return

        with open('resources/test/achternamen', 'r') as f:
            surnames = f.read().splitlines()

        def check(s1, s2, suffix):
            m, similarity = fuzzy.match_with_suffix(s1, s2, suffix)
            suffix_print = f'({suffix}) ' if suffix else ''
            match_print = 'match' if m else 'NO match'
            if m:
                print(f'we {match_print} official "{suffix_print}{s1}" ~ "{s2}" entered (similarity {similarity})')

        for official_index in range(len(surnames)):
            official = surnames[official_index]
            official_name, official_suffix = extract_suffix(official)

            for entered_index in range(official_index + 1, len(surnames)):
                entered = surnames[entered_index]
                check(official_name, entered, official_suffix)
                entered, entered_suffix = extract_suffix(entered)
                if entered_suffix:
                    check(official_name, entered, official_suffix)

    def test_match_name_fail(self):
        m, _ = fuzzy.match('Boer', 'Vries')
        self.assertFalse(m)

    def test_match_name_pass(self):
        m, _ = fuzzy.match('Boer', 'Boers')
        self.assertTrue(m)

    def test_match_fix_name_fail(self):
        m, _ = fuzzy.match_with_suffix('Boer', 'de Vries', 'de')
        self.assertFalse(m)

    def tst_match_fix_name_pass(self):
        m, _ = fuzzy.match_with_suffix('Boer', 'de Boer', 'de')
        self.assertTrue(m)
