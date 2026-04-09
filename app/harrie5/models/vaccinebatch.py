from datetime import datetime

from .model import Model


class VaccinationBatch(Model):
    def __init__(
        self,
        hpk_code: int,
        product_name: str,
        lot_number: str,
        entry_date: datetime.date,
        expiration_date: datetime.date,
    ):
        self.hpk_code = hpk_code
        self.product_name = product_name
        self.lot_number = lot_number
        self.entry_date = datetime.strptime(entry_date, "%Y-%m-%d").date()
        self.expiration_date = datetime.strptime(expiration_date, "%Y-%m-%d").date()
