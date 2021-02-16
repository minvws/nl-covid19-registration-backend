#!/usr/bin/env python
"""
Very simple script to produce a config file from the j2 template and a json
file containing the variables.

Note: The j2 config file is used by ansible during deployment. If you add variables they
have to be added in the ansible as well!
"""

import json
from jinja2 import Template

with open('dev.conf.json', 'r') as infile:
    myvars = json.load(infile)

with open('harrie5.conf.j2', 'r') as infile:
    template = Template(infile.read())

with open('harrie5.conf', 'w') as outfile:
    print(template.render(**myvars), file=outfile)
