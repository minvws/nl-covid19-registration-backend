import re
import copy
from typing import Iterable, Any, Callable


parseFieldsPattern = r'''
    # Look for a pattern of square brackets in string, if found try to determine
    # if it refers to a list or dictionary slice
    #
    # Examples;
    # somelabel[] matches label and slice_empty ()
    # somelabel[1:2] matches label and slice_list (1:2)
    # somelabel[pipo] matches label and slice_dict (pipo)
    #
    # Only the slice found is set, the others will be None.
    #
    (?P<name>[-_a-zA-Z0-9]*)                     # Name of field
        \[                                       # Opening bracket
            (?:                                  # Group next matches without capturing them
                (?P<slice>[-0-9:]*)|             # Match a list slice
                (?P<dict_key>[-_a-zA-Z0-9]*)     # Match a word (dict) slice
            )
        \]                                       # Closing bracket
    '''
reParseFieldName = re.compile(parseFieldsPattern, re.VERBOSE)


def rewrite_key(key: str, data: Iterable, f: Callable) -> Any:
    """Searches fields in a multidimensional dictionary/list (json)data blob.
    The value found will be passed to function f and replaced with the return value of f.

    >>> def hello(val):
            return 'World!'
    >>>
    >>> d = {'some': [{'part': 1},{'of_this'}], 'structure': [{'contains': [{'hello': ''}]}]}
    >>> rewrite_key('structure[].contains[0].hello', d, hello)
    >>> d
    {'some': [{'part': 1},{'of_this'}], 'structure': [{'contains': [{'hello': 'World!'}]}]}
    >>>
    """
    if '.' in key:
        first_part, rest = key.split('.', 1)
    else:
        first_part, rest = key, ''
    if '[' in first_part:
        # fieldname has brackets, use regex to test if we are looking for a list
        # or a dictionary.
        match = reParseFieldName.match(first_part)
        if match:
            match = match.groupdict()
            first_part = match['name']
            if first_part.isdigit():
                first_part = int(first_part)
            my_slice = None
            if match['slice'] is not None:
                # Matches a slice of a list
                my_slice = match['slice']
                if ':' in my_slice:
                    # Start and end are given.
                    start, end = (int(v) if v != '' else None for v in my_slice.split(':'))
                    my_slice = slice(start, end)
                elif my_slice.isdigit():
                    # Only one item from the list, use int index
                    my_slice = int(my_slice)
                else:
                    # Get the whole list, slice(None, None) equals list[:]
                    my_slice = slice(None, None)
            elif match['dict_key'] is not None:
                # Expecting a dictionary, looking for specifick key
                my_slice = match['dict_key']
            if my_slice is not None:
                for found in data[first_part][my_slice]:
                    rewrite_key(rest, found, f)
                return
        else:
            raise KeyError('could not parse key {}'.format(key))
    else:
        if any(v in rest for v in '.['):
            rewrite_key(rest, data[first_part], f)
            return
        if rest == '':
            if isinstance(data, list):
                if first_part.isdigit():
                    first_part = int(first_part)
                    if len(data) < first_part:
                        # Index not in list
                        return
            else:
                if first_part not in data:
                    # key not in dict
                    return
            data[first_part] = f(data[first_part])
            return
        else:
            if isinstance(data, list):
                if rest.isdigit():
                    rest = int(rest)
                    if len(data[first_part]) < rest:
                        # Index not in list
                        return
            else:
                if rest not in data[first_part]:
                    # key not in dict
                    return
            data[first_part][rest] = f(data[first_part][rest])
            return


def get_values(search: str, data: Any) -> Any:
    """returns a list of values found at search (path) endpoints"""
    retList = copy.deepcopy(data)
    for part in search.split('.'):
        if '[' in part:
            match = parseFieldsPattern.match(part)
            if match:
                match = match.groupdict()
                label = match['name'] or part
                if label in retList:
                    retList = retList[label]
                    if isinstance(retList, (list, set)):
                        my_slice = match['slice']
                        if my_slice is not None:
                            if len(my_slice) > 0:
                                # split my_slice in to parts, appending end and step if neccesary
                                my_slice = (my_slice + ':').split(':')[:3]
                                # convert digits to int and empty to None in my_slice
                                my_slice = (int(v) if v != '' else None for v in my_slice)
                                # Convert resulting tuple into a slice object
                                my_slice = slice(*(my_slice))
                            else:
                                # Get all parts
                                my_slice = slice(None, None)
                            retList = retList[my_slice]
                    elif isinstance(retList, dict):
                        if match['slice'] in retList:
                            retList = retList[match['slice']]
                    else:
                        return []
                else:
                    if isinstance(retList, (list, set)):
                        found = []
                        for item in retList:
                            # Add items if found
                            item = get_values(part, item)
                            found.append(item)
                        return found
                    return []
            else:
                raise Exception(f'Could not parse "{part}"')
        else:
            if isinstance(retList, (list, set)):
                if part.isdigit():
                    print('part', part)
                    part = int(part)
                    if len(retList) > part:
                        retList = retList[int(part)]
                    else:
                        # Index not in list
                        retList = []
                else:
                    found = []
                    for item in retList:
                        # Add items if found
                        item = get_values(part, item)
                        found.append(item)
                    retList = found
            elif isinstance(retList, dict):
                if part in retList:
                    retList = retList[part]
                    print('hier', part, retList)
                else:
                    retList = []
    return retList
