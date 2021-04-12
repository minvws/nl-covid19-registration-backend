import re
import copy
from typing import Iterable, Any, Callable


PARSE_FIELDS_PATTERN = r'''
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
RE_PARSE_FIELD_NAME = re.compile(PARSE_FIELDS_PATTERN, re.VERBOSE)


def rewrite_key(key: str, data: Iterable, callback: Callable, *callback_extra_args) -> Any:  # pylint: disable=too-many-return-statements,too-many-branches
    """Searches fields in a multidimensional dictionary/list (json)data blob.
    The value found will be passed to function callback and replaced with the return value of callback.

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
        match = RE_PARSE_FIELD_NAME.match(first_part)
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
                    rewrite_key(rest, found, callback)
                return
        else:
            raise KeyError('could not parse key {}'.format(key))
    else:
        if any(v in rest for v in '.['):
            rewrite_key(rest, data[first_part], callback)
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
            data[first_part] = callback(data[first_part], *callback_extra_args)
            return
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
        if callback_extra_args is None:
            data[first_part][rest] = callback(data[first_part][rest])
        else:
            data[first_part][rest] = callback(data[first_part][rest], *callback_extra_args)
        return


def get_values(search: str, data: Any) -> Any:  # pylint: disable=too-many-branches
    """returns a list of values found at search (path) endpoints"""
    ret_list = copy.deepcopy(data)
    for part in search.split('.'): # pylint: disable=too-many-nested-blocks
        if '[' in part:
            match = RE_PARSE_FIELD_NAME.match(part)
            if match:
                match = match.groupdict()
                label = match['name'] or part
                if label in ret_list:
                    ret_list = ret_list[label]
                    if isinstance(ret_list, (list, set)):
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
                            ret_list = ret_list[my_slice]
                    elif isinstance(ret_list, dict):
                        if match['slice'] in ret_list:
                            ret_list = ret_list[match['slice']]
                    else:
                        return []
                else:
                    if isinstance(ret_list, (list, set)):
                        found = []
                        for item in ret_list:
                            # Add items if found
                            item = get_values(part, item)
                            found.append(item)
                        return found
                    return []
            else:
                raise Exception(f'Could not parse "{part}"')
        else:
            if isinstance(ret_list, (list, set)):
                if part.isdigit():
                    print('part', part)
                    part = int(part)
                    if len(ret_list) > part:
                        ret_list = ret_list[int(part)]
                    else:
                        # Index not in list
                        ret_list = []
                else:
                    found = []
                    for item in ret_list:
                        # Add items if found
                        item = get_values(part, item)
                        found.append(item)
                    ret_list = found
            elif isinstance(ret_list, dict):
                if part in ret_list:
                    ret_list = ret_list[part]
                    print('hier', part, ret_list)
                else:
                    ret_list = []
    return ret_list
