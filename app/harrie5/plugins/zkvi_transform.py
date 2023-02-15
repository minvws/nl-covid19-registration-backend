from dataclasses import dataclass, asdict
from typing import Union

from app.harrie5.models.vaccination import Vaccination

from app.harrie5.services.zkvi.retrieve_medical_dossier import RetrieveMedicalDossier

_SERVICE = RetrieveMedicalDossier()


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['type', 'dossier_id']


# pylint: disable=too-many-instance-attributes
@dataclass(frozen=True)
class ReturnRecord:
    bsn: str
    firstname: str
    infix: str
    surname: str
    date_of_birth: int
    date_of_vaccination: int
    lot_number: str
    location: str
    health_declaration_notes: Union[str, None]
    vaccine_name: Union[str, None]
    vaccination_number: Union[int, None]
    agb_code: str
    health_declaration: bool
    applicator_function: str
    selection_criterion: str
    rivm_opt_in: bool
    doctor_opt_in: bool
    vaccination_complete: bool
    vaccination_booster: int


ENDPOINT_INI_VALUE = 'api_zkvi'
ENDPOINT_MARK_INI_VALUE = 'api_zkvi_mark'
try:
    ZKVI_ENDPOINT = Vaccination.config[ENDPOINT_INI_VALUE]  # pylint: disable=unsubscriptable-object
    ZKVI_ENDPOINT_MARK = Vaccination.config[ENDPOINT_MARK_INI_VALUE]  # pylint: disable=unsubscriptable-object
except:
    ZKVI_ENDPOINT = None
    ZKVI_ENDPOINT_MARK = None


# pylint: disable=redefined-builtin
def transform(type: str, dossier_id: str, mark: bool = True):
    if type != "dossier_vaccination":
        return {}

    if not ZKVI_ENDPOINT:
        # pylint: disable=line-too-long
        raise ValueError("Endpoint has not been defined in config. Please set: 'zkvi_endpoint' in the DEFAULT section.")

    dossier_endpoint = ZKVI_ENDPOINT.format(id=dossier_id)
    dossier_mark_endpoint = ZKVI_ENDPOINT_MARK.format(id=dossier_id)
    resp = _SERVICE.retrieve(dossier_endpoint, dossier_mark_endpoint, dossier_id, mark)

    return asdict(
        ReturnRecord(
            resp['bsn'],
            resp['first_name'],
            resp['prefix_surname'],
            resp['surname'],
            resp['date_of_birth'],
            resp['date_of_vaccination'],
            resp['lot_number'],
            resp['location'],
            resp['health_declaration_notes'],
            resp['vaccine_name'],
            resp['vaccination_number'],
            resp['agb_code'],
            resp['health_declaration'],
            resp['applicator_function'],
            resp['selection_criterion'],
            resp.get('rivm_opt_in', False) == "on",
            resp.get('doctor_opt_in', False) == "on",
            resp.get('vaccination_complete', False) == "on",
            resp.get('vaccination_booster', 0),
        )
    )
