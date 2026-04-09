# -*- coding: utf-8 -*-
"""
This module contains functions for fuzzy string matching.

Fuzziness is achieved by using the Jaro-Winkler similarity.
https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance

"""

import logging
import re
from typing import Union, Tuple

from textdistance import JaroWinkler
import unidecode

# In Dutch, the character 'y' can be synonymous to the character sequence 'ij', so we test also with ij replaced by y
_IJ_RE = re.compile(r'\w*(ij)\w*')

_SIMILARITY_CALCULATOR = JaroWinkler()


def match(str1: str, str2: str, min_score: float = 0.85) -> Tuple[bool, float]:
    """
    Conducts a fuzzy match of two strings. The similarity needs to be more than or equal to the min_score for the
    function to return True.

    s1: str
        the first string to compare
    s2: str
        the second string to compare
    min_score: float
        the minimal similarity score to achieve to return True

    Returns: Tuple[bool, float]
        indicating if there is a match and the similarity that both strings have.

    Matching is done as follows:
    - check if s1 and s2 are identical -> True, 1.0
    - check if the lower case versions of s1 and s2 are identical -> True, 0.999
    - check the similarity of s1 and s2, and if >= min_score -> True, similarity
    - check the similarity of the uni-decoded, lower case versions of s1 and s2 and if >= min_score -> True, similarity
    - replace 'ij' with 'y' and check the similarity of the uni-decoded, lower case versions of s1 and s2, and if
        >= min_score -> True, similarity

    If all of this fails, return False and the most recently calculated similarity

    """
    if str1 == str2:
        logging.info('matched using identical')
        return True, 1.0

    s1_lower = str1.lower()
    s2_lower = str2.lower()

    if s1_lower == s2_lower:
        logging.info('matched using identical lower case')
        return True, 0.999

    similarity = _SIMILARITY_CALCULATOR.similarity(s1_lower, s2_lower)
    if similarity >= min_score:
        logging.info('matched with similarity of %s', similarity)
        return True, similarity

    s1_decoded = unidecode.unidecode(s1_lower)
    s2_decoded = unidecode.unidecode(s2_lower)
    similarity = _SIMILARITY_CALCULATOR.similarity(s1_decoded, s2_decoded)
    if similarity >= min_score:
        logging.info('matched with uni-decoded surname similarity of %s', similarity)
        return True, similarity

    if _IJ_RE.match(s1_decoded) or _IJ_RE.match(s1_decoded):
        s1_ij_replaced = s1_lower.replace('ij', 'y')
        s2_ij_replaced = s2_lower.replace('ij', 'y')
        similarity = _SIMILARITY_CALCULATOR.similarity(s1_ij_replaced, s2_ij_replaced)
        if similarity >= min_score:
            return True, similarity

    return False, similarity


def match_with_suffix(str1: str, str2: str, fix: Union[str, None], min_score: float = 0.85) -> Tuple[bool, float]:
    """
    Check if s1 and s2 are matching, but with the additional feature that we also try combining these with a pre- or
    post-fix.

    s1: str
        first string to compare
    s2: str
        second string to compare
    fix: str or None
        potential fix that is pre- and post- fixed to the first string to see if these match
    min_score: float
        the minimal similarity score to reach in order to match

    Matching is done as follows:
    - check if s1 and s2 match -> True, similarity
    - if there is no given fix -> False, most recently calculated similarity
    - check if pre-fixing the fix to s1 matches s2 -> True, similarity
    - check if post-fixing the fix to s1 matches s2 -> True, similarity

    If all of this fails, return False, most recently calculated similarity
    """
    mymatch, similarity = match(str1, str2, min_score)
    if mymatch:
        return True, similarity

    if fix is None or fix == '':
        return False, similarity

    mymatch, similarity = match(f'{fix} {str1}', str2, min_score)
    if mymatch:
        return True, similarity

    mymatch, similarity = match(f'{str1} {fix}', str2, min_score)
    if mymatch:
        return True, similarity

    return False, similarity
