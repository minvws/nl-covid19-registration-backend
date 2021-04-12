#!/bin/env python3

import queue
import json
import argparse
import configparser
from pprint import pprint

from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.enrich import Enrich
from app.harrie5.models.message import Message


def run(cls, mymessage, myconfig, fields=None):
    queue1 = queue.Queue(maxsize=1)
    queue2 = queue.Queue(maxsize=1)
    err_queue = mymessage.error_queue
    queue1.put(mymessage)
    cls(queue1, queue2, config=myconfig)
    try:
        message2 = queue2.get(timeout=1)
        mymessage = message2
        print('got message from queue')
    except Exception:  # pylint: disable=W0703
        print('timed out')
        if err_queue.full():
            error = err_queue.get()
            print(error.error)
            return False

    if isinstance(fields, list):
        return {
            field: getattr(mymessage, field, 'Not found')
            for field in fields
        }

    queue1.put('stop')
    try:
        stopped = queue2.get(timeout=1)
        if stopped == 'stop':
            print('{} stopped'.format(cls.__name__))
    except Exception:  # pylint: disable=W0703
        pass
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='Decode')
    parser.add_argument('-c', '--config',
                        help='Configuration file',
                        default='harrie5.conf',
                        type=argparse.FileType('r'))
    parser.add_argument('--message',
                        help='The message, in json format',
                        required=True)
    args = parser.parse_args()
    config = configparser.ConfigParser()
    config.read_file(args.config)

    errQueue = queue.Queue(maxsize=1)

    with open(args.message, 'r') as fin:
        rawMessage = json.load(fin)
    uuid = rawMessage['id']

    message = Message(uuid, errQueue, rawMessage)

    pprint(run(DecryptSMIME, message, config, ['rsa_decrypted']))
    pprint(run(DecryptEC, message, config, ['ec_decrypted']))
    pprint(run(Enrich, message, config,
               [v.strip() for v in config['Enrich']['plugins'].split(',')]))

    # validator = Validate(decrypterEC.out_queue, config=config)
