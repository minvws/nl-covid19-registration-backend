#!/usr/bin/env python
"""
Very simple script to produce a config file from the j2 template and a json
file containing the variables.

Note: The j2 config file is used by ansible during deployment. If you add variables they
have to be added in the ansible as well!
"""
import os
import json

from jinja2 import Template


os.environ.setdefault('DB_HOST', 'localhost')
os.environ.setdefault('DB_PORT', '5433')
os.environ.setdefault('DB_NAME', 'backend_db')
os.environ.setdefault('DB_USERNAME', 'zeiko')
os.environ.setdefault('DB_PASSWORD', 'zeiko')
with open('dev.conf.json.j2', 'r') as infile:
    template = Template(infile.read())
myvars = json.loads(template.render(environ=os.environ))

with open('harrie5.conf.j2', 'r') as infile:
    template = Template(infile.read())

with open('harrie5.conf', 'w') as outfile:
    print(template.render(**myvars), file=outfile)
