import logging

from app.harrie5.models.databaserow import DatabaseRow
from app.harrie5.config import config
from app.harrie5.utils import jsonexport


class VaccineBatchSync(DatabaseRow):
    _config_section = "VaccineBatchSync"

    uuid_field = "id"

    table_columns = [
        "id",
        "hpk_code",
        "product_name",
        "lot_number",
        "entry_date",
        "expiration_date",
        "synced"
    ]

    write_columns = { 
        "synced": "synced"
    }

    post_endpoint = config[_config_section]['api_post_sync_vaccine_batch']

    def as_json(self, *args):
        return jsonexport.dumps({
            "hpk_code": self.hpk_code,
            "product_name": self.product_name,
            "lot_number": self.lot_number,
            "entry_date": self.entry_date,
            "expiration_date": self.expiration_date
        })

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM public.vaccine_batches WHERE (synced is false)".format( # nosec
            ", ".join(cls.table_columns),
        ))
        return sql

    def write_sql(self):
        sql = (
            "UPDATE public.vaccine_batches " # nosec
            "SET synced = true "
            "where id={}".format(self.uuid)
        )

        return sql, []
