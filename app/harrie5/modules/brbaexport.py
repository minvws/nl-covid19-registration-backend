from typing import Union
import queue
import logging
import json
from datetime import datetime

import requests

from app.harrie5.models.databasecollection import DatabaseCollection
from app.harrie5.modules.thread import DBThread
from app.harrie5.config import config
from app.harrie5.services.encryption.encryption_service import EncryptionService


class BrBaExport(DBThread):
    # pylint: disable=too-many-instance-attributes
    # pylint: disable=too-many-arguments
    def __init__(self,
                 cls: DatabaseCollection,
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None] = None
                 ):
        super().__init__(None)
        self.in_queue = in_queue
        self.error_queue = error_queue
        self.cls = cls
        self.encryption_service = EncryptionService()
        self.pub_key_url = config[cls.name]['pub_key_endpoint']
        self._pub_key = None

    @property
    def pub_key(self):
        if self._pub_key is None:
            res = requests.get(
                self.pub_key_url,
                cert=(
                    config[self.cls.name]['client_certificate'],
                    config[self.cls.name]['client_key']))
            if res.status_code != 200:
                raise Exception("invalid response: " + str(res.status_code))
            self._pub_key = json.loads(res.content)['data']
        return self._pub_key

    def write_exported_result(self, vaccination_id):
        values = [
            vaccination_id,
            datetime.now(),
            config[self.cls.name]["export_recipient"],
            config[self.cls.name]["export_initiator"]]
        with self.connection.cursor() as cursor:
            cursor.execute("INSERT INTO exported (vaccinations_id, exported_at, recipient, initiator)"
                           " values (%s, %s, %s, %s)", values)

    def process(self, message):
        output = []

        try:
            count = 1
            for row in message.rows:
                try:
                    self.process_entry(output, row.as_dict(), count)
                except Exception as error:  # pylint: disable=broad-except
                    row.error(error)
                    continue
                self.write_exported_result(row.as_dict()['id'])
                count += 1
                if count >= 1000:
                    self.submit(output)
                    self.connection.commit()
                    output = []
                    count = 1
            if count > 1:
                self.submit(output)

        except Exception as error:
            self.connection.rollback()
            logging.error("Exception occurred, rolling back transaction: %s", error)
            raise Exception('Error while processing csv export') from error
        else:
            self.connection.commit()

    def process_entry(self, output_array, entry, row_number):
        decrypted_payload = self.encryption_service.decrypt(entry['payload'])
        row = self.get_row_from_entry(entry, decrypted_payload, row_number)
        encrypted_row = {}
        for key in row:
            if key == "pubkey":
                encrypted_row[key] = row[key]
            else:
                encrypted_row[key] = self.encryption_service.encrypt_with_pubkey(self.pub_key, row[key])
        output_array.append(encrypted_row)

    def get_row_from_entry(self,
                           entry,
                           decrypted_payload,
                           row_number):
        type_of_identification = entry['type_of_identification']
        if entry['first_vaccination'] and (not entry['second_vaccination']):
            vaccination_date = entry['first_vaccination']
            vaccination_number = 1
        elif entry['second_vaccination'] and (not entry['first_vaccination']):
            vaccination_date = entry['second_vaccination']
            vaccination_number = 2
        else:
            raise Exception(
                "Record is both or neither first and second vaccination database error?! first: {}, second: {}"
                .format(
                entry['first_vaccination'],
                entry['first_vaccination']))
        return {
            "type": entry['type_of_identification'],
            "bsn": (decrypted_payload["bsn"]
                    if type_of_identification.lower() == "bsn"
                    else None),
            "lot_number": entry['lot_number'],
            "location": entry['city'],
            "zorgnummer": (decrypted_payload["zorgnummer"]
                           if type_of_identification.lower() == "znr"
                           else None),
            "surname": (
                decrypted_payload["surname"]
                if type_of_identification.lower() != "no-opt-in"
                else None),
            "date_of_birth": self.get_date_of_birth(
                decrypted_payload["date_of_birth"],
                type_of_identification.lower()),
            "date_of_vaccination": vaccination_date,
            "note": decrypted_payload["note"],
            "vaccine_name": entry['vaccine_name'],
            "vaccination_number": vaccination_number,
            "agb_code": entry['agb_code'],
            "applicator": entry['applicator'],
            "applicator_function": None,  # Functie van de prikker?? Das toch prikker?
            "selection_criterion": entry['selection_criterion'],
            "row_number": row_number,
            "pubkey": self.pub_key}

    def submit(self, output):
        data = {"vaccinations": output}
        reply = requests.request(method="POST",
                                 # headers=headers,
                                 url=config[self.cls.name]["upload_endpoint"],
                                 cert=(config[self.cls.name]['client_certificate'],
                                       config[self.cls.name]['client_key']),
                                 json=data)

        json_response = None
        try:
            json_response = reply.json()
        except ValueError:
            logging.debug("Unable to parse response")

        if reply.status_code != 200 or (json_response and len(json_response["errors"]) != 0):
            raise Exception("Failed to post vaccinations, response: {}: {}"
                            .format(reply.status_code, reply.content))

    @staticmethod
    def get_date_of_birth(date_of_birth, type_of_identification):
        if type_of_identification == 'no-opt-in' and len(date_of_birth) != 4:
            raise Exception("date {} does not concede to {}"
                            .format(date_of_birth, type_of_identification))
        return date_of_birth
