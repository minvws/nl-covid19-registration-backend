#!/bin/env python3
import argparse
import csv
import io
from datetime import datetime
from typing import List
import logging
import nacl.secret
import nacl.hash
from nacl.encoding import Base64Encoder

from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.config import config
from app.harrie5.services.zkvi.vaccinebatchservice import VaccinationBatchService
from app.harrie5.modules.dbservice import DatabaseService
from tools.create_csv import ExportRow, Exporter, Writer, ExportResultVaccination, Postcode2Service


class ExportedRow(ExportRow):
    @classmethod
    def sql(cls, dpv210, zkvi_dossier):
        return (
            "SELECT {}"  # nosec: hardcoded_sql_expressions
            " FROM vaccinations v"
            " WHERE type_of_identification IN ({})"
            " AND EXISTS (SELECT vaccinations_id FROM exported WHERE vaccinations_id = v.id "
            " AND dpv210 = {} AND export_row_sha256 IS NULL)"
            " AND validated = TRUE LIMIT 1000;".format(
                ", ".join(cls.table_columns),
                (
                    "'no-opt-in','bescas','sedula','zorgnummer'"
                    if dpv210
                    else ("'dossier_vaccination'" if zkvi_dossier else "'bsn'")
                ),
                "true" if dpv210 else "false",
            )
        )


def create_exports(exporter):
    exported_result_210 = exporter.update_export(dpv210=True, zkvi_dossier=False)
    exported_result_161 = exporter.update_export(dpv210=False, zkvi_dossier=True)
    exported_result = exporter.update_export(dpv210=False, zkvi_dossier=False)

    return exported_result + exported_result_210 + exported_result_161


def set_export_row_sha256_empty_str(db_service, vaccination_id: int):
    logging.warning("Setting the export_row_sha256 for vaccination_id=%s to an empty string", vaccination_id)
    query = "UPDATE exported SET export_row_sha256 = '' WHERE vaccinations_id = %s;"
    db_service.execute_query(query, value_map=(vaccination_id,))


def update_hashes(exports, db_service):
    count = 0
    for export in exports:
        count += 1
        try:
            query = "UPDATE exported SET export_row_sha256 = %s WHERE vaccinations_id = %s;"
            db_service.execute_query(query, value_map=(export.sh256, export.vaccination_id))
        except Exception as error:  # pylint: disable=broad-except
            logging.warning(
                "Failed to update export_row_sha256 for vaccination_id: %i. Error: %s", export.vaccination_id, error
            )
            set_export_row_sha256_empty_str(db_service, export.vaccination_id)

    return count


class RedoExporter(Exporter):
    def update_export(self, dpv210, zkvi_dossier) -> List[ExportResultVaccination]:
        """
        Calculate the sha-256 for all previously exported vaccinations that don't have this value yet

        Returns a list of vaccination objects: vaccination_id, sh256, line_number
        """
        csvfile = io.StringIO()
        hashes = {}
        wrapper = Writer(csvfile.write, lambda csv_row_str: self.add_hash_key_value_pair(hashes, csv_row_str))
        csvwriter = csv.writer(wrapper, delimiter=';')

        export_vaccinations = []
        amount = 0

        ExportedRow.sql(dpv210, zkvi_dossier)
        rows = self.db.execute_query(ExportedRow.sql(dpv210, zkvi_dossier))
        for row_data in rows:
            try:
                row = ExportedRow(
                    self.box,
                    self.bsn_service,
                    self.vaccination_batch_collection,
                    self.postcode2_service,
                    row_data,
                    self.first_ever,
                )
                row.validate()

                csv_row = row.get_csv_row(dpv210)
                csvwriter.writerow(csv_row)
                amount += 1
                export_vaccinations.append(ExportResultVaccination(row.get_id(), amount, hashes[amount - 1]))
            except Exception as error:  # pylint: disable=broad-except
                error_string = str(error)
                if len(error_string) > 512:
                    error_string = error_string[:512] + "..."
                logging.warning("could not export vaccination with id %s: %s", row_data[0], error_string)
                set_export_row_sha256_empty_str(self._db, row_data[0])

        return export_vaccinations


def main():  # pylint: disable=too-many-locals
    parser = argparse.ArgumentParser(prog='Create CSV export')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=argparse.FileType('r')
    )
    args = parser.parse_args()
    config.read_file(args.config)  # Load configuration file into the global configuration object
    first_ever = datetime.strptime(config['main']['first_vaccination_date'], "%Y-%m-%d").date()

    # Load keys
    _, key = RetrieveHSMKey().rawkey_from_file(filename_ini_value='encrypt_key_file')
    box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)

    exporter = RedoExporter(box, first_ever, BSNOpvragenService(), VaccinationBatchService(), Postcode2Service())
    db_service = DatabaseService()

    updated = -1
    while updated != 0:
        all_exports = create_exports(exporter)
        updated = update_hashes(all_exports, db_service)


if __name__ == '__main__':
    main()
