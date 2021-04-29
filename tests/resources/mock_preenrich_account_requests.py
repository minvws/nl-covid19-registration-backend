import queue

from app.harrie5.config import config

QUEUE_LIMIT = config['DEFAULT']['queuelimit']

account_request_json_phyisician = {
    'uuid': '6c52b821-3783-4c1c-b4da-c6bedcc84b36',
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'exception': None,
    'stage': 'Enrich',
    'notification': None,
    'validations': {
        'bsn_is_test': True
    },
    '_error': None,
    'payload': {
        'id': '6c52b821-3783-4c1c-b4da-c6bedcc84b36',
        'keyid_server': '4FEDBE3CAA871D9E805B2641A4C846772915E065',
        'keyid_client': '4c3a32c869e82440caa9b833f3d9617a641812ae6960dbec667d44ea42b708d7',
        'registration': '-----BEGIN CMS-----\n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\n-----END CMS-----\n', # pylint: disable=line-too-long
        'synchronised_at': None,
        'synchronised': False
    },
    'rsa_decrypted': {
        'name': 'Max',
        'bsn': '9Ck5d7kmlt+P74r4sRfkYML5Wmx46fCEv3uwRr9J/gF1wLBqxt7hs0jSzjqriiHOCM0wQQXtUcYK',
        'email': 'max@example.nl',
        'phone': '0687452356',
        'expected_vaccinations': 'Mo4a5E4HYgP5cInAby9XyG5sqqbMA/O6FvWwa+x82EcUmOzgQQdR9DoQlCc9RBUSVbIp',
        'signup_with_otp': 0,
        'metadata': {
            'ip': '172.31.0.1',
            'useragent': 'Mozilla/5.0 (X11; Linux x86_64; rv:87.0) Gecko/20100101 Firefox/87.0'
        },
        'created_at': '2021-04-21T14:33:53.282260Z',
        'delivery_name': 'Driebergen',
        'delivery_zipcode': '8989HK',
        'delivery_house_number': '89',
        'delivery_bag_result': [],
        'organisations': [
            {
                'practice_name': 'Huisartspraktijk Groen en van Vugt',
                'commerce_number': '30262346',
                'zipcode': '3941JK',
                'house_number': '23',
                'practice_phone':
                '0698745623',
                'kvk_info': {
                    'kvkNumber': '30262346',
                    'branchNumber': '000010782028',
                    'rsin': '805092067',
                    'tradeNames': {
                        'businessName': 'Huisartspraktijk Groen en van Vugt',
                        'shortBusinessName': 'Maatschap Huisartspraktijk P.P. Groen',
                        'currentTradeNames': [
                            'Huisartspraktijk Groen en van Vugt',
                            'Huisartspraktijk P.P. Groen'
                        ],
                    'currentNames': [
                        'Maatschap Huisartspraktijk P.P. Groen'
                        ]
                    },
                    'hasEntryInBusinessRegister': True,
                    'hasNonMailingIndication': False,
                    'isLegalPerson': False,
                    'isBranch': True,
                    'isMainBranch': True,
                    'addresses': [
                        {
                            'type': 'vestigingsadres',
                            'street': 'Dorpsstraat',
                            'houseNumber': '23',
                            'houseNumberAddition': '',
                            'postalCode': '3941JK',
                            'city': 'Doorn',
                            'country': 'Nederland'
                        }
                    ],
                    'websites': [
                        'www.huisartsgroen.nl'
                        ]
                    },
                    'bag_info': {
                        'omschrijving': 'Dorpsstraat 23, 3941JK Doorn',
                        'identificatie': 'adr-83c34caf32fd33211663c9ec266dfc70',
                        '_links': {
                            'adres': {
                                'href': 'https://api.bag.kadaster.nl/lvbag/individuelebevragingen/v2/adressen?zoekresultaatIdentificatie=adr-83c34caf32fd33211663c9ec266dfc700' # pylint: disable=line-too-long
                                }
                            }
                        }
                    }
        ]
    },
    'ec_decrypted': {
        'name': 'Max',
        'bsn': '987654321',
        'email': 'max@example.nl',
        'phone': '0687452356',
        'expected_vaccinations': '199',
        'signup_with_otp': 0,
        'metadata': {
            'ip': '172.31.0.1', 'useragent': 'Mozilla/5.0 (X11; Linux x86_64; rv:87.0) Gecko/20100101 Firefox/87.0'
        },
        'created_at': '2021-04-21T14:33:53.282260Z',
        'delivery_name': 'Driebergen',
        'delivery_zipcode': '8989HK',
        'delivery_house_number': '89',
        'delivery_bag_result': [],
        'organisations': [
            {
                'practice_name': 'Huisartspraktijk Groen en van Vugt',
                'commerce_number': '30262346',
                'zipcode': '3941JK',
                'house_number': '23',
                'practice_phone': '0698745623',
                'kvk_info': {
                    'kvkNumber': '30262346',
                    'branchNumber': '000010782028',
                    'rsin': '805092067',
                    'tradeNames': {
                        'businessName': 'Huisartspraktijk Groen en van Vugt',
                        'shortBusinessName': 'Maatschap Huisartspraktijk P.P. Groen',
                        'currentTradeNames': [
                            'Huisartspraktijk Groen en van Vugt',
                            'Huisartspraktijk P.P. Groen'
                        ],
                    'currentNames': [
                        'Maatschap Huisartspraktijk P.P. Groen'
                    ]
                },
                'hasEntryInBusinessRegister': True,
                'hasNonMailingIndication': False,
                'isLegalPerson': False,
                'isBranch': True,
                'isMainBranch': True,
                'addresses': [
                    {
                        'type': 'vestigingsadres',
                        'street': 'Dorpsstraat',
                        'houseNumber': '23',
                        'houseNumberAddition': '',
                        'postalCode': '3941JK',
                        'city': 'Doorn',
                        'country': 'Nederland'
                    }
                ],
                'websites': [
                    'www.huisartsgroen.nl'
                ]
            },
            'bag_info': {
                'omschrijving': 'Dorpsstraat 23, 3941JK Doorn',
                'identificatie': 'adr-83c34caf32fd33211663c9ec266dfc70',
                '_links': {
                    'adres': {
                        'href': 'https://api.bag.kadaster.nl/lvbag/individuelebevragingen/v2/adressen?zoekresultaatIdentificatie=adr-83c34caf32fd33211663c9ec266dfc70' # pylint: disable=line-too-long
                        }
                    }
                }
            }
        ]
    }
}
