import queue

from app.harrie5.config import config

QUEUE_LIMIT = config['DEFAULT']['queuelimit']

bsn_enrich_entry_json = {
    'uuid': 'e1a5588c-5e1b-4cbe-a136-655bacaa6e53',
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'exception': None,
    'stage': 'Enrich',
    'notification': None,
    'validations': {
        'bsn': True,
        'vaccination_lot': True
    },
    '_error': None,
    'payload': {
        'keyid_server': '77C644C01AA1FA233543926B083DA6A351362C59',
        'keyid_client': '4c3a32c869e82440caa9b833f3d9617a641812ae6960dbec667d44ea42b708d7', # pylint: disable=line-too-long
        'registration': '-----BEGIN CMS-----\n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\nzDsX+X3BDKhOTwAAAAAAAAAAAAA=\n-----END CMS-----\n', # pylint: disable=line-too-long
        'synchronised_at': None,
        'id': 'e1a5588c-5e1b-4cbe-a136-655bacaa6e53',
        'synchronised': False
    },
    'rsa_decrypted': {
        'source': 'GhlR7NQbincmC47WMSEJHdZJkzR+pmd1roP5ArrXrlZifdtqVG65UqGjs5+AAAXLQibd',
        'type': 'cU0GyHzH7t3Sm/Fr7pFyC12Ic+T/Gkm08LhHNVk2/Ad+uX8U9ru5UNPYdIQ/lKoTZ7ch',
        'bsn': '3ybFx960hmGtRhXWL7MEK4rGRSRmKv+yhGLiqHoo5Rhvv18XntBnEY3fZtSqOW+X2MZdmtNxWggF',
        'zorgnummer': 'gaYevoqCNwb9MI/YhcnhKr0/Ztjw4WgrphnscgmKnlVonSvWtJKQmPUep3krEy8o',
        'surname': 'gYxsrfV/rhp1SghU+R61kizPq/3Wgnj1aCDEsEXqpWj0tMHBx66j1yqnNDx8O42rXynmE22oFsj6yKD3SS4c+O2p',
        'date_of_birth': 'b0/sNgmZGwVCG31sHUNguWDwqDczsc+I6NtGSmyPI04x0eHUT9/omBzJ6adu84LUPen+5Q==',
        'date_of_vaccination': 'K1AWS2XaJ21Kb69zXkkROJ6/ruHUukgK96prXMFvmQPlODnlzsIXjmRKqLHgsYo6FZP1tJyXZrepjg==',
        'lot_number': 'h1AybIPrDn4554GkRfe00bPOKpgxQdljHd1y4FFflmgbTbnXcqVA/bqKPDrqdRquHiMg7nSskOX1',
        'location': 'RUCO1Ivu7BJNHnNdHAVdrnMj7elyQtVwfZ/iQEDB3weXxJ+hXw2mjaGGu8LyDlmY',
        'note': 'npqC6GrRkS9vkoqFop+18UtawokCskgRl+0aCSQljDUMIDj7rojMdnqrWWOM8nC1',
        'vaccine_name': 'gWPQqAGSDURIQbzJ726h7pL8QNTbnpKsKBogx1X3+3e2cNQQ+6Kdx4yvyFW3ahAtWYpODUw4eaSbUGto1x8sJTqET2a1wd3ROCHjUtCRFhGNpfGgsg==', # pylint: disable=line-too-long
        'vaccination_number': 'I7RnzRFH0Bmo/dHpiJpC+rvMW3hD1M1Dyl3EqUmp1X0a4HtEDJNrjr7u3w9hKvBdaw==',
        'agb_code': 'KFjAh8mLhfXFzvi8FAbIoV3/en9UQEx6lUgxWgu7cWd2sxUkYUz7326Z2uLOaARI',
        'applicator': 'rE81RrMD8/pSdRiKEc6UIYXGvfXce9340oLXP6Loc1ao6+DkLH/eJQbRH6QlxT1/',
        'applicator_function': 'L0HYmsxX58Gac52KriYIECwUJetsw/ZN3kgHFo7Hs0Ness8C92So6PqAHilIcII7',
        'selection_criterion': 'gKUG67HL25Rg1K+EQ6XlU5ZJFgAySIsiIO+GOIlGug94WkMulrCOfREHaoB6jBCR',
        'row_number': 'aTydWoC6vMd+ITTPBssZNCgIy632kKPEzh53uy9dU1m7FZTKlKn3qeO21QoHVWVc',
        'filename': '8+e/+Zdexz6vpKFLIhpFPqzEYyULLxH9Jc7BemVnoXnMlVUo0qumgxb2Y1oAdv38',
        'first_name': 'qv9dtaXiv9MJOyEXI6MBUZ0c5TOQeh+OzhtSPWlBCFdPIgV8QxL4IYsZHbTPa4En',
        'sedula': 'V+cGI2LFUsxOJv0Jl9OyRveyXd5roGzJbuPbmLzvbXWpUc65as4q4IDo14cMRSUk',
        'prefix_surname': 'MpQvBTgbVsl1DEYBGL4DOzo1skR/KCGyqfWidJh2DQDFYFl2CRqWNGWI7v+34MRw',
        'island_code': 'zuEmyKymdN4h8S+TpqhQrl7Ix5kxlWuzwivRIjGfHxwTqSenhKmd1G2zuLFY03mB',
        'street_name': 'lsFBBk4h/l4v9hIRB4Y+iYZr8KKA9MVgjp2ZOFMF3j+nuDFjzOiMGlDc1tsYyxSc',
        'registrant': 'admin@example.nl',
        'datetime': '2021-04-01T15:40:05+01:00'
    },
    'ec_decrypted': {
        'source': 'web',
        'type': 'bsn',
        'bsn': '123456782',
        'zorgnummer': '',
        'surname': 'Test_Geslachtsnaam',
        'date_of_birth': '2000',
        'date_of_vaccination': '2021-03-30',
        'lot_number': '300042698',
        'location': '', 'note': '',
        'vaccine_name': 'COVID-19 VACCIN MODERNA INJVLST 0,5ML',
        'vaccination_number': '1',
        'agb_code': '',
        'applicator': '',
        'applicator_function': '',
        'selection_criterion': '',
        'row_number': '',
        'filename': '',
        'first_name': 'qv9dtaXiv9MJOyEXI6MBUZ0c5TOQeh+OzhtSPWlBCFdPIgV8QxL4IYsZHbTPa4En',
        'sedula': 'V+cGI2LFUsxOJv0Jl9OyRveyXd5roGzJbuPbmLzvbXWpUc65as4q4IDo14cMRSUk',
        'prefix_surname': 'MpQvBTgbVsl1DEYBGL4DOzo1skR/KCGyqfWidJh2DQDFYFl2CRqWNGWI7v+34MRw',
        'island_code': 'zuEmyKymdN4h8S+TpqhQrl7Ix5kxlWuzwivRIjGfHxwTqSenhKmd1G2zuLFY03mB',
        'street_name': 'lsFBBk4h/l4v9hIRB4Y+iYZr8KKA9MVgjp2ZOFMF3j+nuDFjzOiMGlDc1tsYyxSc',
        'registrant': 'admin@example.nl',
        'datetime': '2021-04-01T15:40:05+01:00'
    }
}

nooptin_enrich_entry_json = {
    'uuid': '5e61eef4-44f8-401f-83f9-319d3ce196e1',
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'exception': None,
    'stage': 'Enrich',
    'notification': None,
    'validations': {
        'bsn': False,
        'bsn_is_test': True,
        'vaccination_lot': True
    },
    '_error': None,
    'payload': {
        'keyid_server': '77C644C01AA1FA233543926B083DA6A351362C59',
        'keyid_client': '4c3a32c869e82440caa9b833f3d9617a641812ae6960dbec667d44ea42b708d7',
        'registration': '-----BEGIN CMS-----\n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\n-----END CMS-----\n', # pylint: disable=line-too-long
        'synchronised_at': None,
        'id': '5e61eef4-44f8-401f-83f9-319d3ce196e1',
        'synchronised': False
    },
    'rsa_decrypted': {
        'source': '04WouPV4Xc5VkTj0Tcu3InIzhriZQmmfoTYi05NqfyISLMKOFdcRG87gki/dyR2WSrps',
        'row_number': 'FlNWUQz/r1Fdolb8ySS1/feAu4lCO3vJvNOrPHkab2uhbnR9lolt4q61gysAAk2H',
        'filename': 'cSNYaz2/4Qlt+uWmJOZWRWlp9sb6tWzYCjiwTh1GCXUJZA9y1PkREYPX1XUxqswy',
        'type': 'rYgxPND6UC+qQ20rMLzLJst1jYoMnIboCj4clEiFExVZ3o3l/ase0kdSCAArNQ9XEZ+gqnjpy4ti',
        'sedula': 'DKOsUE589yQ375rVqQDr0OyyLZk0fV9YtCh1ZhNDzwfptJYlsDSMGmMST7gF3ljR',
        'bsn': 'iSnwp6OnALQkGlgz3ekZ+HL20vezZrVUo8YBWw5e7H0uId1DuxP9Fp0cwXEe4m/Q',
        'zorgnummer': 'v+wcDltvjLmFmmtzQYJXNioTFEOiuVGIZgencvxR+yKSed397L2KGMmQJ82y4Va/',
        'date_of_birth': 'CEl06pejM92k0NA+Wy3BzMlrIH3OCoZnL5x4zfJEi3e4vyTlg2t3rjQikyW7DPob',
        'first_name': 'qZ4UAJCsjRYK0oWmPNga3ggSuJLovh7ER+l3vjyxEgG1y1PMJJT5mCGZpLwPJvJp',
        'prefix_surname': 'Pug2jieF05R0N5ITayl3bWwXw0xA9trbdfQFcHzB5nCpFuX9m6KUomKPHRh4wqGk',
        'surname': '+jeEjDqT9PpKNfoQf6bWTDeQpAXNVQroGyrueIP09jUl6bCaKaL5S73NPBVftqHV',
        'island_code': 'h/EyK6niHxOZCwgFExS9xCeX9YeifbI1rXfjCWoRg0nN8QOmWLgLc98cBtqgLEyf',
        'location': 'tIo9vQVaSJKYd13njaVMR0IFen1FmTN94ndvcFEFF3zABeD9+JEmZKoDQ3FqGWRPguqRdE4=',
        'street_name': '6lyp/PcbXscZtO7XQW+8r9JEZwELaqXAIpX2WO1ueHjoltnPvaZbhpYjpgTY99f/',
        'date_of_vaccination': 'GDCHwpnTlM7rm34YHxJ1k9uejSj6+cdwZcFtByuvMkwdDM9rdcbHKcnkpc2X8BCLYt+cZF+/2tRTgA==',
        'vaccine_name': 'e1HK9QX5H55xBdDFiRWIucHcTTfexRibJnijyo4TOmUdEPZVVnGLos5eQzJHFgiPTkccpZINTJqOArarVuUTkha+Y++zWWCXKtPHbOjmNcKv/rckQQ==',  # pylint: disable=line-too-long
        'lot_number': 'KrwXrC/ADRS5ZOCcxhdfx8qSF4LjmT7SKds0AFDr2Q2STFTBd6PCw2hwv+RwIGzIwXSFdmprqyRJ',
        'vaccination_number': '0QlbyCKYLqpzPU+9iGJZaSuavLW/z2uisCrghxIMbSO3gYGIvpYGcdHSx9qINPFVGg==',
        'agb_code': 'ezlINt0p/hZRTAxpxccPKX9k3FGnANfuNgSx59Ysb0MdNe+NYBxYRQqu/4iBlwwx',
        'applicator': 'zX1yYvFrw3OT5EdXrFSzyA4DUYpHxjVtC+9U+6KtNxNBrr38UXRVOpC1CO67Ju66',
        'applicator_function': 'yJ9zLMpYjrGBh9DC2g6DKHD8XvCbqHSXz7ZBaeQk7z0cmZRi06w6FBvBfCfF3JQz',
        'selection_criterion': 'zEhTyGf6XudRBKoUqHX7neUl/s/T0TUxbeQdwSRSYwhqMvrSsd1YhJp7gXOdKtvF',
        'note': 'c7oApAgURO7hW232fjUDCREFUKsMOtT356tEJl5AKRyxtHycaxAStqsb5zY62Wke',
        'registrant': 'admin@example.nl',
        'datetime': '2021-04-08T13:23:56+01:00'
    },
    'ec_decrypted': {
        'source': 'web',
        'row_number': '',
        'filename': '',
        'type': 'no-opt-in',
        'sedula': 'DKOsUE589yQ375rVqQDr0OyyLZk0fV9YtCh1ZhNDzwfptJYlsDSMGmMST7gF3ljR',
        'bsn': '',
        'zorgnummer': '',
        'date_of_birth': '',
        'first_name': 'qZ4UAJCsjRYK0oWmPNga3ggSuJLovh7ER+l3vjyxEgG1y1PMJJT5mCGZpLwPJvJp',
        'prefix_surname': 'Pug2jieF05R0N5ITayl3bWwXw0xA9trbdfQFcHzB5nCpFuX9m6KUomKPHRh4wqGk',
        'surname': '',
        'island_code': 'h/EyK6niHxOZCwgFExS9xCeX9YeifbI1rXfjCWoRg0nN8QOmWLgLc98cBtqgLEyf',
        'location': 'Doorn',
        'street_name': '6lyp/PcbXscZtO7XQW+8r9JEZwELaqXAIpX2WO1ueHjoltnPvaZbhpYjpgTY99f/',
        'date_of_vaccination': '2021-04-07',
        'vaccine_name': 'COVID-19 VACCIN MODERNA INJVLST 0,5ML',
        'lot_number': '300042698',
        'vaccination_number': '1',
        'agb_code': '',
        'applicator': '',
        'applicator_function': '',
        'selection_criterion': '',
        'note': '',
        'registrant': 'admin@example.nl',
        'datetime': '2021-04-08T13:23:56+01:00'
    }
}

sedula_enrich_entry_json = {
    'uuid': 'c952a0e2-0062-46f-bbf2-29ff17ef8a8e',
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'exception': None,
    'stage': 'Enrich',
    'notification': None,
    'validations': {
        'bsn': False,
        'bsn_is_test': True,
        'vaccination_lot': True
    },
    '_error': None,
    'payload': {
        'keyid_server': '77C644C01AA1FA233543926B083DA6A351362C59',
        'keyid_client': '4c3a32c869e82440caa9b833f3d9617a641812ae6960dbec667d44ea42b708d7',
        'registration': '-----BEGIN CMS-----\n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\nAAAAAA==\n-----END CMS-----\n', # pylint: disable=line-too-long
        'synchronised_at': None,
        'id': 'c952a0e2-0062-476f-bbf2-29ff17ef8a8e',
        'synchronised': False
    },
    'rsa_decrypted': {
        'source': '/1an6lxisnl0B7r4p888nh4THSqo10TQp5mJ0kt1jVWyF6AjdynvxlIsW5UvFFUky0xf',
        'row_number': '+Bu493Yg6ReLiWfcNUInh4Z8BHgnaThD4wSH8o/WMnPHugL/DlQfFv0Ak7Xfsl19',
        'filename': 'DGhp/4TJPCivSc0Z65IRtv9CesRUrDojvK6SuEnYezkG80ZTmWzOpvLDhpuVnsFc',
        'type': 'ZHoCRmpI91zBzgGbSWqc7d8oZsrDY2p22cjFdl7wtkuS/7YdfSzcPcA7+e9aIm7xlGOtGdi2',
        'sedula': 'Ogzz4EGZM+F6edUf9g0wbM7RnKR0DpKZc8+M8NcWyzuCK6btdWGJ2XwUQI0errc4uRT6M83N3gKq',
        'bsn': 'hNQOZQqV1YcMXru1xxZ8AfiyOZNhWPal5wUFrGZuNWsXgPk8FnZ5BQqjGbOuxNZJ',
        'zorgnummer': 'yRYeq/mB+uYBg7p2QP22bxiUpIs2Q69/zUCbe298CD2R4k3ypPSooxOD6Zj+xQsl',
        'date_of_birth': 'A8nLaIUWcwtc7bd3H02gQAoMYPilaujJulmvI1TvUndtm9kV6AGaxkQT6Te/P6d2NkVw5dZ/bKfoXQ==',
        'first_name': '6Js7d2glBGrOQ3rwVNWHjGoz11boNBjJfqmr8z+Q5Uja9MefqUtNlZu2BYUQWf0jhRxBwQ==',
        'prefix_surname': 'BTTSjsZZOmmyR6+F0ZUvVC1ZI0utZZTd0iHI8UB64CAqrZrIZzfYbl4sDJCSC9M6',
        'surname': '/Mh19hZHPenR+5PAvmIeZYYmY25f9SS9kVLqXaJLvk1Zcmac7trmGteQebeEAeS9',
        'island_code': '9EGZ0CKTQj02chf7C1vTP/xGR18h7CrKixdpAKvtORL8vRpfDAQFGM210aP0HXKtagwenQ==',
        'location': 'VnIvGv5rpH9B/GRQumiqcOOVYu7oR0Tm/SsxCP4CQCiTtgewqy4wiZ8DzrSWJHUb44vmYNM/u2M=',
        'street_name': 'uNZx9N0Te3sOaYGxpaHZRBoAxCaqOVQHQhoW2tWRlVHoJOvi4lnFhsuPPtEY1PW6rGuOzkxI22P1fSw=',
        'date_of_vaccination': 'Jn6y/ZW6SOTnYTKG8QvsMoAyxsypJP+Ee3xzqsMSIARmYImxDRotFNHXJNtVJCxuKThJjFvRTEcZgQ==',
        'vaccine_name': 'kWfrOUpNPosKCjr5XVpnABuCZRbp3pdx3EpkYa4hiVIPOdhpOWg1m4IwrFhBRDczD1C+vT6YWBm7bypeQidKHPhxYJH/DugHchbGOmFXUZTDzt6gsg==', # pylint: disable=line-too-long
        'lot_number': 'P5kHsQis3DbrY9nuUyn/kotkQgNMpzdji/tQrPIYfntSmcx29yOpbEbFG1huZb3xo42M1QguPA+S',
        'vaccination_number': 'E53EK434bzlmRA3YclOpHd2EdQmTZnLRB3ESFNQAEDN5gO4HCo9MgEWZYC53V5tHkg==',
        'agb_code': 'ZrjrgyB8E+vX9jeDNZBI/FLth0jQs8WJlbfSNsmlxSVdZvRNki+cyZuF6Mdkz1sG',
        'applicator': 'TtILdukkMDuB8PusFmHSTMLW5NzLwuFabguWt5oINjOpYIK8Y/Yp/7163Rjn6STg',
        'applicator_function': '2JYmG/dKEVXKWk0S9k0F+SJaph96iEy11Fi/jv7CC2W2rYw3G/y4+/SxY86hJgx6',
        'selection_criterion': 'zCRJg5UjxKq3SU25oPD7tagqGdkVcG/N1UTT9thfphvGnEb9m0RG95VeDVmjZ/B2',
        'note': 'Rl6pY3Dcp0rP+znUfD1rjYHGlPXThUuBmu27zB2CTwZxA3e3AfRow5BHUxk2gZnw',
        'registrant': 'admin@example.nl',
        'datetime': '2021-04-08T13:54:36+01:00'
    },
    'ec_decrypted': {
        'source': 'web',
        'row_number': '',
        'filename': '',
        'type': 'sedula',
        'sedula': 'Ogzz4EGZM+F6edUf9g0wbM7RnKR0DpKZc8+M8NcWyzuCK6btdWGJ2XwUQI0errc4uRT6M83N3gKq',
        'bsn': '',
        'zorgnummer': '',
        'date_of_birth': '2012-03-07',
        'first_name': '6Js7d2glBGrOQ3rwVNWHjGoz11boNBjJfqmr8z+Q5Uja9MefqUtNlZu2BYUQWf0jhRxBwQ==',
        'prefix_surname': 'BTTSjsZZOmmyR6+F0ZUvVC1ZI0utZZTd0iHI8UB64CAqrZrIZzfYbl4sDJCSC9M6',
        'surname': '',
        'island_code': '9EGZ0CKTQj02chf7C1vTP/xGR18h7CrKixdpAKvtORL8vRpfDAQFGM210aP0HXKtagwenQ==',
        'location': 'Janssens',
        'street_name': 'uNZx9N0Te3sOaYGxpaHZRBoAxCaqOVQHQhoW2tWRlVHoJOvi4lnFhsuPPtEY1PW6rGuOzkxI22P1fSw=',
        'date_of_vaccination': '2021-04-07',
        'vaccine_name': 'COVID-19 VACCIN MODERNA INJVLST 0,5ML',
        'lot_number': '300042698',
        'vaccination_number': '1',
        'agb_code': '',
        'applicator': '',
        'applicator_function': '',
        'selection_criterion': '',
        'note': '',
        'registrant': 'admin@example.nl',
        'datetime': '2021-04-08T13:54:36+01:00'
    }
}
