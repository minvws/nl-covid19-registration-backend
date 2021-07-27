# pylint: skip-file

import os
import logging
from flask import Flask, json, request, make_response, jsonify

fake_request_file = 'resources/inspections/fake_inspection_request.json'

FLASK_PORT = os.environ.get('FLASK_PORT', 8000)
FLASK_HOST = os.environ.get('FLASK_HOST', '0.0.0.0')  # nosec only for local use....

api = Flask(__name__)


#  Helper methods
def get_json(filename):
    with open(filename, 'r') as f:
        fake_request_file = json.loads(''.join(f.readlines()))
    return fake_request_file


"""
  Below methods define the API endpoints for the harrie4 mocking service
"""


@api.route('/inspection_request', methods=['GET'])
def get_inspection_requests():
    return jsonify(get_json(fake_request_file))


@api.route('/inspection_request/<uuid>', methods=['POST'])
def post_inspection(uuid):
    print("Inspection post on UUID:{}, with data: {}".format(uuid, request.data))
    return make_response({'uuid': uuid, 'status_code': 200})

@api.route('/response_code/<code>', methods=['GET', 'POST'])
def get_response_code(code):
    return make_response(code, code)

@api.route('/echo', methods=['GET', 'POST'])
def get_echo():
    key = request.args.get('key', default="", type=str)
    value = request.args.get('value', default="", type=str)
    code = request.args.get('code', default=200, type=int)
    if value.lower() == "false":
        value = False
    elif value.lower() == "true":
        value = True
    elif value.isnumeric():
        value = int(value)
    data = request.get_json(force=True, silent=True)
    if data:
        if isinstance(data, dict):
            resp = data
        else:
            return data
    else:
        resp = {}
    form_data = request.form
    if form_data and isinstance(form_data, dict):
        resp.update(form_data)
    if key != "" and value != "":
        resp[key] = value
    return jsonify(resp), code

if __name__ == '__main__':
    api.run(port=FLASK_PORT, host=FLASK_HOST, ssl_context='adhoc')
