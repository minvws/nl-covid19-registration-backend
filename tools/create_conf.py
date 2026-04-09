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
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path('.env.dev'))

os.environ.setdefault('DB_HOST', os.getenv('DB_HOST'))
os.environ.setdefault('DB_PORT', os.getenv('DB_PORT'))
os.environ.setdefault('DB_NAME', os.getenv('DB_NAME'))
os.environ.setdefault('DB_USERNAME', os.getenv('DB_USERNAME'))
os.environ.setdefault('DB_PASSWORD', os.getenv('DB_PASSWORD'))

with open('dev.conf.json.j2', 'r') as infile:
    template = Template(infile.read())
myvars = json.loads(template.render(environ=os.environ))

with open('harrie5.conf.j2', 'r') as infile:
    template = Template(infile.read())

with open('harrie5.conf', 'w') as outfile:
    print(template.render(**myvars), file=outfile)
