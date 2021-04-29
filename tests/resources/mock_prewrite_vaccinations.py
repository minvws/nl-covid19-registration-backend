import queue

from app.harrie5.config import config

QUEUE_LIMIT = config['DEFAULT']['queuelimit']

dossier_vaccination_write_entry_json = {
    'uuid': '6dd9fbdb-b476-4701-b7a6-276cf8755204',
    'error_queue': queue.Queue(QUEUE_LIMIT),
    'exception': None,
    'stage': 'WriteVaccinations',
    'notification': None,
    'validations': {
        'bsn': False,
        'bsn_is_test': True
    },
    '_error': None,
    'payload': '{"nonce": "UCkHmJz7BxS1s6O2j8yWG+3EoIz+/ZD8", "ctext": "RYld9eP14hudVzlT+gFHvT2YWA7yyzTHYPa5G5+3bz9Ozn3qbTr6hNlxECCg7gAoLBxZUSiOCpzQFG3xD9zZUtkJg0iYuCcVYrxBYjautKljqUSdpEEOAihuaMmxEG4mOSSZNNJyAGiyrJ/Yf8WOG7X42c9jnEfte3+PfHItlrhIKYUb243pgda4u9ftLeTOJBMWyCzOhMM5WM+ju7t8PIxDm7+FzC3+UaLPgdFzUFMbSstkxxZjV/jSOnuJo9BxCbUtycjTqg5MBfIic9VS/03mpDVZQ6x+MktVK+fU5akE4ZDflPAyUsZ3J9MQDfoq", "keyid": "549cbcf75346f335ee55e0379e8e8980bc047b9b1896c3be889851201425a975"}', # pylint: disable=line-too-long
    'rsa_decrypted': {
        'source': 'Jv541tD/Ho8pn8iGGqG4iE5OgmovYbnTjYVu06eElAY4tg5xrHCKRDb6gqI+Y9BCOX5X',
        'row_number': 'BoHfMrXh94gmiSniLQA1yz4O6fGlt8FmQyXmloZefnEiycLOZZl1UgipUARdX9jV',
        'filename': 'tyi/F4qKfW3RXKSA0SyCanEKnHFnEthjE+CKc8E5ClVqeZYU3O3YiMQWBJYaNfdl',
        'type': 'NGESAmJTA9CsE0CAAK4zxO1vPWN7vTCanbjpLi0MTwbIC7RWICSQ91Flfvuxa75vBHpR0C3F2Fg7kHKKlHMR9Ix91A==',
        'dossier_id': 'GTK4BH',
        'vaccine_name': 'o7WHRTlv8oBe/rQ+PdTwO4yc/icqebQruiKcSwfFuQH0CF8OLkBXJAqZtjw+NaU3NRIdME6e1vW/Z3iGmpGPkQeg+fklokysgHDe/9v2uzxyDDDJ', # pylint: disable=line-too-long
        'lot_number': 'G+TXV//RZmtTiYeurQKIidhyrVeVp5nVvFyXd1sPzDc6+2KtyvtAJlZ+dJFs1u0MgXZIwKyM',
        'date_of_vaccination': '4cSFyDqhbKnWYd4I0c6D5miFOuuVi5YMgBav69BTTTuB8jiLfbfu0oRkqPSRIp4nPlCHRcoulOzZUQ==',
        'bsn': '8z0wiQxRUUqZ69htYy0sGZBufEdFmmSxlsX6cDD2I2FwNKiJF9BWjQRTgff8uuqv',
        'zorgnummer': 'y0IljS2CYJOrUx7p1TkSyiHw1/YK1RcuZTacIWu3gTWU5QomO/4BH422Aak6T/g5',
        'surname': '+juVkrtUKi8Phk1JR3YRUy8ojYRV6BNV6aPfJ0gJHht60f3C36CkVjKPAAzyJQmm',
        'date_of_birth': 'EQQ8A8FoN0jICGtcG6pUse0lQnwqJNK5fbvzYOZnl3yc524Gx6KCILG06Ubi93iP',
        'location': 'i0ZxwYrEp8rFbTs2biJ+pqerhe8VdlHtsQ/tgg6CZBKlfJSu5HwsBzALnfJYo5I/',
        'vaccination_number': 'yKqCwSmeHvXtd0ltYvJtq1++XmZVcYOLT4NFP5dzaQFoZHLxA+xKWzGOv2cXAZud',
        'applicator': '+zJ//U7Yvt0X1yEeJ7S2lXZfgZdY17E3ayUI2/fuIyPE5ItHxMSLhfO8El17LNDz',
        'agb_code': 'IzVPcBatl+PwZOldYQXs6/8ytf3InsAXGt6FxsS0/TTZ3WSZGgmNXRs0s+OdN0j1',
        'applicator_function': 'J5p+3q+rkMJUl+3quCZ7ywpkaI9wlA3ZXOTiH3q+elelRwzvS/x47GBhQSjcm5zl',
        'selection_criterion': 'OAmfdIOgN2+juYNcxtvVjpTEVZgfBnXLVignFOwdvEM99yo09hp1dngIjBIHr8Vq',
        'note': '8OoYYEy/ZeLuVpQhGflSYehugLexq8B3VBsmSyVsIFpWRiTtUHzushObxqI9KobI',
        'first_name': 'JMfWzBkirDWqJs520mwR6tK7cNXpec6hoVCJbJlr6DEU4BwzWS/SoozmVV3Vh8sK',
        'prefix_surname': '9O1CMK0lzoPeZj3mcsYpF20rS7cr1CVsgFfXAYte6BXdLuKsYdPCfH8z55VN8EBd',
        'island_code': 'BP+4zPR+aHaiLswB2SfwljGcPne1Pfwv10OE2EAQRlxMrZ0rKS0HwWJrLZBHKm7s',
        'street_name': 'JSy/OTVe26pp2ZPla0zJ22DWGKZ+pdQLCG4moGxptlf+AxUk1namGuhqKWzJqtDz',
        'sedula': 'z6j2F4BzxVpUl5+ol3+bYipXhFQ6R+Tsg5m7zqTp+C2IgI91dM7DC23VLSict6p6',
        'registrant': 'test@test.test',
        'datetime': '2021-04-28T12:41:33+01:00'
    },
    'ec_decrypted': {
        'source': 'web',
        'row_number': '',
        'filename': '',
        'type': 'dossier_vaccination',
        'dossier_id': 'GTK4BH',
        'vaccine_name': '',
        'lot_number': '',
        'date_of_vaccination': '2021-04-28',
        'bsn': '',
        'zorgnummer': '',
        'surname': '',
        'date_of_birth': '1970-05-01',
        'location': 'TestLocatie',
        'vaccination_number': '1',
        'applicator': '',
        'agb_code': '',
        'applicator_function': '',
        'selection_criterion': 3,
        'note': '',
        'first_name': 'JMfWzBkirDWqJs520mwR6tK7cNXpec6hoVCJbJlr6DEU4BwzWS/SoozmVV3Vh8sK',
        'prefix_surname': '9O1CMK0lzoPeZj3mcsYpF20rS7cr1CVsgFfXAYte6BXdLuKsYdPCfH8z55VN8EBd',
        'island_code': 'BP+4zPR+aHaiLswB2SfwljGcPne1Pfwv10OE2EAQRlxMrZ0rKS0HwWJrLZBHKm7s',
        'street_name': 'JSy/OTVe26pp2ZPla0zJ22DWGKZ+pdQLCG4moGxptlf+AxUk1namGuhqKWzJqtDz',
        'sedula': 'z6j2F4BzxVpUl5+ol3+bYipXhFQ6R+Tsg5m7zqTp+C2IgI91dM7DC23VLSict6p6',
        'registrant': 'test@test.test',
        'datetime': '2021-04-28T12:41:33+01:00',
        'health_declaration': 'on',
        'rivm_opt_in': 'on',
        'first_vaccination': '2021-04-28',
        'second_vaccination': None,
        'postal_code_digits': None,
        'year_of_birth': 1970,
        'gender': 'o',
        'date_of_birth_bsn': None,
        'city': '',
        'region': '',
        'type_of_identification': 'dossier_vaccination',
        'vaccination_location_postal_code_digits': 0
    },
    'digest': '797b8e05ad21b4b9c90fb56ad87fcf90b17a60640f28db64fc8a356697022cee',
    'orig_message': '{"keyid_server": "2F9502E232266F4130720B66D0856FE8ADD39316,42D5625DE8BC2E1B3FE4B8FA7EB5213811ED3381", "keyid_client": "0272f74a72636c7766119bffdec8086280c464be04916490d52d8b34ee829775", "registration": "-----BEGIN CMS-----\\r\\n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\\r\\nAAA=\\r\\n-----END CMS-----\\r\\n", "synchronised_at": null, "id": "6dd9fbdb-b476-4701-b7a6-276cf8755204", "synchronised": false}', # pylint: disable=line-too-long
}
