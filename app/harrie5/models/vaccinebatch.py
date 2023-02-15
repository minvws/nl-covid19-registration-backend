from datetime import datetime

from .model import Model


class VaccinationBatch(Model):
    def __init__(
            self, id: int, hpk_code: int, product_name: str, lot_number: str, entry_date: datetime.date,
            expiration_date: str, updated_at: datetime, created_at: datetime
    ):
        self.id = id
        self.hpk_code = hpk_code
        self.product_name = product_name
        self.lot_number = lot_number
        self.entry_date = entry_date
        self.expiration_date = expiration_date
        self.updated_at = updated_at
        self.created_at = created_at
