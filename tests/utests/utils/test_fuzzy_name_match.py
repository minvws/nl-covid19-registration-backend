import unittest
from typing import Tuple, Union

from app.harrie5.utils import fuzzy


def extract_suffix(string: str) -> Tuple[str, Union[str, None]]:
    split = string.split(',')
    if len(split) == 1:
        return string, None
    return split[0].strip(), split[1].strip()


class TestFuzzyNameMatch(unittest.TestCase):
    def test_check_names(self):
        # TODO: ?
        # pylint: disable=unreachable
        return

        with open('resources/test/achternamen', 'r') as file:
            surnames = file.read().splitlines()

        def check(string1, string2, suffix):
            match, similarity = fuzzy.match_with_suffix(string1, string2, suffix)
            suffix_print = f'({suffix}) ' if suffix else ''
            match_print = 'match' if match else 'NO match'
            if match:
                print(
                    f'we {match_print} official "{suffix_print}{string1}" ~ "{string2}" entered (similarity {similarity})'
                )

        for official_index, official in enumerate(surnames):
            official_name, official_suffix = extract_suffix(official)

            for entered_index in range(official_index + 1, len(surnames)):
                entered = surnames[entered_index]
                check(official_name, entered, official_suffix)
                entered, entered_suffix = extract_suffix(entered)
                if entered_suffix:
                    check(official_name, entered, official_suffix)

    def test_match_name_fail(self):
        match, _ = fuzzy.match('Boer', 'Vries')
        self.assertFalse(match)

    def test_match_name_pass(self):
        match, _ = fuzzy.match('Boer', 'Boers')
        self.assertTrue(match)

    def test_match_fix_name_fail(self):
        match, _ = fuzzy.match_with_suffix('Boer', 'de Vries', 'de')
        self.assertFalse(match)

    def tst_match_fix_name_pass(self):
        match, _ = fuzzy.match_with_suffix('Boer', 'de Boer', 'de')
        self.assertTrue(match)
