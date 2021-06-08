from .message import Message


class VaccinationRedo(Message):
    _config_section = "VaccinationRedo"

    @property
    def type_of_identification(self):
        return self.ec_decrypted['type']
