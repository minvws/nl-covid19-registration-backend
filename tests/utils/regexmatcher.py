
import re


class RegexMatcher():
    """Comparable regex, applies regex on string and returns True or False
    >>> regString = RegexMatcher(r'^pipo$')
    >>> 'pipo' == regString
    True
    >>> 'not pipo' == regString
    False
    >>> reqString == 'pipo'
    True
    """
    def __init__(self, regex):
        self.regex = re.compile(regex)

    def __eq__(self, other):
        return self.regex.search(other) is not None

    def __ne__(self, other):
        return self.regex.search(other) is None
