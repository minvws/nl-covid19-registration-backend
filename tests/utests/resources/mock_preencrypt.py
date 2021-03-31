import uuid
import queue

from app.harrie5.config import config

QUEUE_LIMIT = config['DEFAULT']['queuelimit']

# I have added the full messages as dict, so that when the config changes for the digests, we still have working tests.
bsn_encrypt_entry_json = {
    'uuid': '477da533-48d6-47e0-b8df-566df86ea259',
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'stage': 'Encrypt',
    'validations': {
        'vaccination_lot': True
        },
    'payload': {
        'keyid_server': '7FEAB42E0297D6EC4C674F0A5A1E479CFDE93166',
        'keyid_client': '8f0cf28562ab090619529a66ac5ec4b79d757c13f3e67fe8a53792882b67a118',
        'registration': '-----BEGIN CMS-----\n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\n-----END CMS-----\n', # pylint: disable=line-too-long
        'synchronised_at': None,
        'id': '477da533-48d6-47e0-b8df-566df86ea259',
        'synchronised': False
        },
    'rsa_decrypted': {
        'source': '9C33nwvRNXlmHuIYQLZk4JHG6gwXFHwa/NJw5H5umT5bjHufNWk1YxNSIMwxUkglFYSc',
        'type': 'nzMAy5JhfBaOqFrI5SGdEbk1ef4SbDqxGYChX4NinU4JCTorRGHCcKTn5yez5s9XbHhc',
        'bsn': 'N1D2H7puM82eU0puo4FYHiEoMqwdNQHF+UU+jAou71Srxpy1qGjTy+T4+she1ygKmHrmNCD8uoGD',
        'zorgnummer': 'tBJaBXGJkznEKW99gHQk50Nh4LX2cnqJchrjYEUfNkVfSkLNKtzl6XxuxwJrtd64',
        'surname': 'Oxbc5soYT0gir+pcs8SqGTEY2beEGSzQy9iKa6LDly990c3FocSEyziRGYI7NnzGT1p13JOpQSo=',
        'date_of_birth': 'jmzeN+1syndBcM70YsoMkttE8SK7lr7K53sf/1dZBwVfS26HpFCJQ8TeL6LXrxx8opw4JQ==',
        'date_of_vaccination': 'xE44kEZsz1fof8EgHBlZgNLmAp+tMQl9cc8s2/LkzyNbaSdRWPzMg/yWoNrHG95otfz74rPrihhmgA==',
        'lot_number': '8sRyr2YbxbObLSiULlAo8xxO/jhbNAk0McXnfkbCdRWehpX6MfOwZaWs4Wbw3Fu8S8h90EJu',
        'location': 'NC3ZWzGDnlTm+H8ZM2Ca2WFbR0Y483Hmu7KYVaGkWE9LJ6zfCWAwV1zVO7bnpG38GAEVKJyuqnb9ZL174hTPjdFybQ==',
        'note': '7j6tw17VLa6vzNtSsHIJmrQxSZHYf8ZPModfA0Dri2K5JGB5wCOMG0LwedkolTmz',
        'vaccine_name': 'bQQS9JeVK7wHksNUBgHgnSNELCML2oO2f69Pm5GAWDVVpKWhDZDFL1hCNpuKRATxco+9yhuwn3sjkOZMFlbYvpYwmQGwRxrtYrcXdng/CcCj75Ui', # pylint: disable=line-too-long
        'vaccination_number': 'R+3kITmwfSGh/uhX44a064bLSPEeQzDAbWC1RBGKnVLgf3XJjD8pNfOn29jzSVvS2g==',
        'agb_code': 'jvy/IR2r8DFqV9nZ7UQue2GLDOGfihmtHxUE8BuajCuT7asnBhA7fDEfYOg8O+B8',
        'applicator': 'Tr5vgxsEoWvHWlzni05auREFRRGOft7SHotxt885mwLDoM1o9m5iFXcfdUVLdRCx',
        'applicator_function': 'rziLWxNp45wAh3y3OcnjC4ybgcojxJf65TQ5hrI78iL8Qawda10ttw90be69JqU/',
        'selection_criterion': 'AvTWXWZJhJtww3lhXrfiKyI2c7mBCHbd3X4TlLQ8LmEbosBqpRaKmHNm5XV4CGIXWQ==',
        'row_number': 'SaHo1xoE3L4PITx/lPmpeFkB2hjMGBNgNwzC2nObuxnqOqaJuZe0dhz1dw2eCUOg',
        'filename': 'e9alHDa9if4gCzzp6frP4b8Dv5YhtTddbB0iY4dRNiB8IRVntNHTqfjQnDVqR5PJ',
        'registrant': 'admin@admin.nl',
        'datetime': '2021-03-17T13:16:37+01:00'
    },
    'ec_decrypted': {
        'source': 'web',
        'type': 'bsn',
        'bsn': '000000279',
        'zorgnummer': '',
        'surname': 'TestNaam',
        'date_of_birth': '1980',
        'date_of_vaccination': '2021-03-12',
        'lot_number': 'EJ6134',
        'location': 'Test_Geboorteplaats',
        'note': '',
        'vaccine_name': 'COVID-19 VACCIN PFIZER INJVLST 0,3ML',
        'vaccination_number': '1',
        'agb_code': '',
        'applicator': '',
        'applicator_function': '',
        'selection_criterion': 1,
        'row_number': '',
        'filename': '',
        'registrant': 'admin@admin.nl',
        'datetime': '2021-03-17T13:16:37+01:00',
        'first_vaccination': '2021-03-12',
        'second_vaccination': None,
        'postal_code_digits': None,
        'year_of_birth': None,
        'gender': 'o',
        'date_of_birth_bsn': None,
        'city': '',
        'region': '',
        'type_of_identification': 'bsn',
        'vaccination_location_postal_code_digits': 0
    }
}

nooptin_encrypt_entry_json = {
    'uuid': 'f3cfd71f-57a9-477f-a7cc-3108e160f78b',
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'exception': None,
    'stage': 'Encrypt',
    'notification': None,
    'validations': {
        'vaccination_lot': True
        },
    '_error': None,
    'payload': {
        'keyid_server': '7FEAB42E0297D6EC4C674F0A5A1E479CFDE93166',
        'keyid_client': '8f0cf28562ab090619529a66ac5ec4b79d757c13f3e67fe8a53792882b67a118',
        'registration': '-----BEGIN CMS-----\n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\n-----END CMS-----\n', # pylint: disable=line-too-long
        'synchronised_at': None,
        'id': 'f3cfd71f-57a9-477f-a7cc-3108e160f78b',
        'synchronised': False
    },
    'rsa_decrypted': {
        'source': 'Jt1sJD42mftO7P2WgfuL/iN+PqX7HVeATUTdLTiy1iEoISRSu8MxIxIvQQSr41eN35FM',
        'type': 'Ctw3U7kkLOr/ksP85gvvMQv59R23VdR527z9WNHWiTDszB2zFwL/YavUZOBbSWhVoHuXN5lcSgXM',
        'bsn': '32Dom7fyxfHBd7BJkVibr00p8ZV6iVJwF5/b2s6nvGtmV2ehvsHTU+nhYIKUDyeU',
        'zorgnummer': 'o0+7wAZ50t7sRmevdO8PmjrZSil8h4bR8alGjx/J0Ct8IcvrRHwhbCzkPDY8etiG',
        'surname': 'sQSihgVpuRAu7RwjUdw3+1aLISmMQZoA0q23x8OJRy3ngRK086pWpgMHh9ZYozRM',
        'date_of_birth': 'Dwc14E0WyI//lwxjPTgbjzW20NJmX4M6IwZAo7fxVADumpGoqo/Czupa4DIdcmqw',
        'date_of_vaccination': 'CSuWSOf73EM66Ej7SXRUSMoh+LMGTbTSiELUoxYObnV9TR2jOtQLOFfPUfsw8tQJUXpmcD/Uc0xsWA==',
        'lot_number': 'jp2efeP72eGXZ0gZlKSWXPxknfIxEo1AOYoeiyyP/jLfX/bvWjJrbsk6HNiHv9dDnvYrG/qP',
        'location': 'tR6JzP1Z3LYUa59tBNZWbG9uDXC/y54npLdzcyL7OTureOx7JCWrS7FK8ZTrjIe/zRu7OinLFw5EBn3pJhF+pbKiTmBRWQ==',
        'note': 'x8bJ67qL6rEfzheHk4Z82mDYl1GbSdf8pkYv9X8QBUeupDPPsjbxszYw7AZeovBP',
        'vaccine_name': 'QTsjdBlWCeWl4/KvVu7v9hxeMHb9T8D2IzEuo8EtrQCtiUB8KhTqqwoNeADUkZJYycHgFiEto9jsYxJwxZAg5sSzvvz4a9Vz2GtbE2HeQLIqjRDF', # pylint: disable=line-too-long
        'vaccination_number': '9x3W2fYt7od4upvmlWROfrFREok18vFzFszhAXqfenFKHAHhnp+Vwtt2LTv5VBbR0g==',
        'agb_code': '4ki6frPWLotPHqOYAqEhP5R349cm/JxBpCAH+I2u5CxPQkPeFxqFzVYtaeevrHMW',
        'applicator': 'Spb/DD2QmU1otAFKSr0yVcyPHk7sztB43qtYSVNT/HxHldpHE1n7+7Y4elxx6gtG',
        'applicator_function': '/sZJO1EmpVesFjHpaeIp6TOVVQZpBhyG9UfaOD8+qkJz+wPsWa04emDON9G7XfSr',
        'selection_criterion': 'dilhd+tROzVizMT7Oio/iUw1IfcGL+G3Zr7WlRfmBFF6uNwJ2HwPLPT0EYBYMRlIdQ==',
        'row_number': 'f4YqKCTtwWQlJstHYxy8+VrVjgc15TsXRW11/i3md39cdSJrSbtXnBjmoMGky0Tt',
        'filename': 'RC1WTHeIHf2R2X7p7bglgSDVx5ZsR6WTlKkFIqVdFkRm9xvAkNC4mb2Z6RinjN+R',
        'registrant': 'admin@admin.nl', 'datetime': '2021-03-17T14:04:22+01:00'
    },
    'ec_decrypted': {
        'source': 'web',
        'type': 'no-opt-in',
        'bsn': '',
        'zorgnummer': '',
        'surname': '',
        'date_of_birth': '',
        'date_of_vaccination': '2021-03-10',
        'lot_number': 'EJ6134',
        'location': 'NOOPTIN_Geboorteplaats',
        'note': '',
        'vaccine_name': 'COVID-19 VACCIN PFIZER INJVLST 0,3ML',
        'vaccination_number': '1',
        'agb_code': '',
        'applicator': '',
        'applicator_function': '',
        'selection_criterion': 1,
        'row_number': '',
        'filename': '',
        'registrant': 'admin@admin.nl',
        'datetime': '2021-03-17T14:04:22+01:00',
        'first_vaccination': '2021-03-10',
        'second_vaccination': None,
        'postal_code_digits': None,
        'year_of_birth': None,
        'type_of_identification': 'no-opt-in',
        'vaccination_location_postal_code_digits': 0
    }
}

sedula_uuid = str(uuid.uuid4())
sedula_encrypt_entry_json = {
    'uuid': sedula_uuid,
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'exception': None,
    'stage': 'Encrypt',
    'notification': None,
    'validations': {
        'vaccination_lot': True
        },
    '_error': None,
    'payload': {
        'keyid_server': '7FEAB42E0297D6EC4C674F0A5A1E479CFDE93166',
        'keyid_client': '8f0cf28562ab090619529a66ac5ec4b79d757c13f3e67fe8a53792882b67a118',
        'registration': '-----BEGIN CMS-----\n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\n-----END CMS-----\n', # pylint: disable=line-too-long
        'synchronised_at': None,
        'id': sedula_uuid,
        'synchronised': False
    },
    'rsa_decrypted': {
        'source': 'Jt1sJD42mftO7P2WgfuL/iN+PqX7HVeATUTdLTiy1iEoISRSu8MxIxIvQQSr41eN35FM',
        'type': 'Ctw3U7kkLOr/ksP85gvvMQv59R23VdR527z9WNHWiTDszB2zFwL/YavUZOBbSWhVoHuXN5lcSgXM',
        'bsn': '32Dom7fyxfHBd7BJkVibr00p8ZV6iVJwF5/b2s6nvGtmV2ehvsHTU+nhYIKUDyeU',
        'zorgnummer': 'o0+7wAZ50t7sRmevdO8PmjrZSil8h4bR8alGjx/J0Ct8IcvrRHwhbCzkPDY8etiG',
        'surname': 'sQSihgVpuRAu7RwjUdw3+1aLISmMQZoA0q23x8OJRy3ngRK086pWpgMHh9ZYozRM',
        'date_of_birth': 'Dwc14E0WyI//lwxjPTgbjzW20NJmX4M6IwZAo7fxVADumpGoqo/Czupa4DIdcmqw',
        'date_of_vaccination': 'CSuWSOf73EM66Ej7SXRUSMoh+LMGTbTSiELUoxYObnV9TR2jOtQLOFfPUfsw8tQJUXpmcD/Uc0xsWA==',
        'lot_number': 'jp2efeP72eGXZ0gZlKSWXPxknfIxEo1AOYoeiyyP/jLfX/bvWjJrbsk6HNiHv9dDnvYrG/qP',
        'location': 'tR6JzP1Z3LYUa59tBNZWbG9uDXC/y54npLdzcyL7OTureOx7JCWrS7FK8ZTrjIe/zRu7OinLFw5EBn3pJhF+pbKiTmBRWQ==',
        'note': 'x8bJ67qL6rEfzheHk4Z82mDYl1GbSdf8pkYv9X8QBUeupDPPsjbxszYw7AZeovBP',
        'vaccine_name': 'QTsjdBlWCeWl4/KvVu7v9hxeMHb9T8D2IzEuo8EtrQCtiUB8KhTqqwoNeADUkZJYycHgFiEto9jsYxJwxZAg5sSzvvz4a9Vz2GtbE2HeQLIqjRDF', # pylint: disable=line-too-long
        'vaccination_number': '9x3W2fYt7od4upvmlWROfrFREok18vFzFszhAXqfenFKHAHhnp+Vwtt2LTv5VBbR0g==',
        'agb_code': '4ki6frPWLotPHqOYAqEhP5R349cm/JxBpCAH+I2u5CxPQkPeFxqFzVYtaeevrHMW',
        'applicator': 'Spb/DD2QmU1otAFKSr0yVcyPHk7sztB43qtYSVNT/HxHldpHE1n7+7Y4elxx6gtG',
        'applicator_function': '/sZJO1EmpVesFjHpaeIp6TOVVQZpBhyG9UfaOD8+qkJz+wPsWa04emDON9G7XfSr',
        'selection_criterion': 'dilhd+tROzVizMT7Oio/iUw1IfcGL+G3Zr7WlRfmBFF6uNwJ2HwPLPT0EYBYMRlIdQ==',
        'row_number': 'f4YqKCTtwWQlJstHYxy8+VrVjgc15TsXRW11/i3md39cdSJrSbtXnBjmoMGky0Tt',
        'filename': 'RC1WTHeIHf2R2X7p7bglgSDVx5ZsR6WTlKkFIqVdFkRm9xvAkNC4mb2Z6RinjN+R',
        'registrant': 'admin@admin.nl', 'datetime': '2021-03-17T14:04:22+01:00'
    },
    'ec_decrypted': {
        'source': 'web',
        'type': 'sedula',
        'bsn': '',
        'zorgnummer': '',
        'surname': '',
        'date_of_birth': '',
        'date_of_vaccination': '2021-03-10',
        'lot_number': 'EJ6134',
        'location': 'NOOPTIN_Geboorteplaats',
        'note': '',
        'vaccine_name': 'COVID-19 VACCIN PFIZER INJVLST 0,3ML',
        'vaccination_number': '1',
        'agb_code': '',
        'applicator': '',
        'applicator_function': '',
        'selection_criterion': 1,
        'row_number': '',
        'filename': '',
        'registrant': 'admin@admin.nl',
        'datetime': '2021-03-17T14:04:22+01:00',
        'first_vaccination': '2021-03-10',
        'second_vaccination': None,
        'postal_code_digits': None,
        'year_of_birth': None,
        'type_of_identification': 'sedula',
        'vaccination_location_postal_code_digits': 0
    }
}
