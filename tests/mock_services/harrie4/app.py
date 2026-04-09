# pylint: skip-file

import os
from flask import Flask, json, request, make_response, jsonify

FLASK_PORT = os.environ.get('FLASK_PORT', 8000)
FLASK_HOST = os.environ.get('FLASK_HOST', '0.0.0.0')  # nosec only for local use....

api = Flask(__name__)

#  Helper methods

"""
  Below methods define the API endpoints for the harrie4 mocking service
"""


@api.route('/response_code/<code>', methods=['GET', 'POST'])
def get_response_code(code):
    return make_response(code, code)


@api.route('/registrants/random', methods=['GET'])
def get_random_registrant():
    return jsonify(id=1234), 200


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
