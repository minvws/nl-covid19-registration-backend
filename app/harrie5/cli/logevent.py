"""Declares :class:`LogEvent`."""

import argparse
import json
import sys
import socket
import getpass
from collections import OrderedDict
from typing import Any
from typing import Dict
from typing import List
from typing import Tuple
from copy import copy


# pylint: disable=too-many-instance-attributes
class LogEvent:
    __module__: str = 'app.harrie5.cli'
    args: argparse.Namespace
    oid: str

    event_code: str
    relation: str
    activity_code: str
    activity: str
    application: str
    user_role: str
    log_action: str
    source: str
    authorization: str
    consent_profile: str
    access_control: str
    external_id: str

    def __init__(self, args: argparse.Namespace, config, event_code: str, external_id: str = None):
        self.logging_config = config['Logging']
        self.consent_profile = self.logging_config['consent_profile']
        self.access_control = self.logging_config['access_control']
        self.authorization = self.logging_config['authorization']
        self.source = f"{config['DEFAULT']['app_env']}/{config['DEFAULT']['app_name']}/{config['DEFAULT']['app_mode']}"
        self.user_role = self.logging_config['user_role']
        self.app_name = config['DEFAULT']['app_name']
        self.relation = self.logging_config['relation']

        self.args = args
        self.oid = config['main']['oid']
        self.event_code = event_code
        self.set_activity(event_code)
        self.set_activity_code(self.oid)
        self.external_id = external_id

    @property
    def data(self) -> Dict[str, Any]:
        params = copy(self.script_params)

        # Here we distinguish between parameters that are passed by default, and extra search params because of privacy
        # The default params are all booleans and we don't care about what value those have
        lookup_params = []
        default_params = [
            "maximum",
            "private",
            "showprivate",
            "checkbsn",
            "updatevalided",
            "exported",
            "notexported",
            "bsn",
            "zorgnummer",
            "ticket",
        ]
        for key in self.script_params.keys():
            if key not in default_params:
                lookup_params.append(key)
                params.pop(key)

        return_obj = {
            'params': params,
            'lookup_params': lookup_params,
            'script': {'name': self.script_name},
        }

        # If we use the Redo tool an external_id is not applicable
        if self.external_id:
            return_obj['external_id'] = self.external_id

        return return_obj

    @property
    def script_name(self) -> str:
        return sys.argv[0]

    @property
    def script_params(self) -> Dict[str, Any]:
        return {k: v for k, v in vars(self.args).items() if k != 'config' and v is not None}

    @staticmethod
    def get_user() -> str:
        return f'{getpass.getuser()}@{socket.gethostname()}'  # pylint: disable=no-member

    def set_activity_code(self, oid: str) -> None:
        """Construct the activity code using an Object Identifier (OID)."""
        self.activity_code = f"{oid},{self.app_name},{self.event_code},{self.activity}"

    def dict(self) -> OrderedDict:
        """Return the parameters of the event as an ordered dictionary."""
        return OrderedDict(
            [
                ('relation', self.relation),
                ('user', self.get_user()),
                ('activity_code', self.activity_code),
                ('activity', self.activity),
                ('user_role', self.user_role),
                ('source', self.source),
                ('authorization', self.authorization),
                ('consent_profile', self.consent_profile),
                ('access_control', self.access_control),
                ('data', self.data),
            ]
        )

    def row(self, encrypter: Any) -> OrderedDict:
        return OrderedDict(
            [
                ('user_email', self.get_user()),
                ('request', encrypter(json.dumps(self.dict()))),
                ('event_code', self.event_code),
                ('action_code', self.log_action),
                ('allowed_admin_view', True),
                ('bsn_external', ''),
            ]
        )

    def set_activity(self, code) -> None:
        if code == '090001':
            self.activity = 'Beheerinzage'
            self.log_action = 'READ'
        elif code == '090002':
            self.activity = 'Beheermutatie'
            self.log_action = 'UPDATE'

    def sql(self, encrypter: Any) -> Tuple[str, List[Any]]:
        """Return a tuple containing the SQL statement to insert the audit
        log and its values.
        """
        row = self.row(encrypter=encrypter)
        columns = row.keys()
        sql = "INSERT INTO audit_trails ({}) VALUES ".format(", ".join(columns))  # nosec
        sql += "({})".format(", ".join(['%s'] * len(columns)))
        return sql, list(row.values())

    def require_ticket(self) -> None:
        while not self.args.ticket:
            self.args.ticket = input(
                'Personal data requested. Please enter the ticket number corresponding with this request:\n'
            )
