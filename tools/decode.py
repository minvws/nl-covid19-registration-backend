#!/bin/env python3

import queue
import json
import argparse
import configparser
from pprint import pprint

from app.harrie5.modules import DecryptSMIME
from app.harrie5.modules import DecryptEC
from app.harrie5.modules import Enrich
from app.harrie5.model import Message


def run(cls, message, config, fields=None):
    queue1 = queue.Queue(maxsize=1)
    queue2 = queue.Queue(maxsize=1)
    errQueue = message.errQueue
    queue1.put(message)
    cls(queue1, queue2, config=config)
    try:
        message2 = queue2.get(timeout=1)
        message = message2
        print('got message from queue')
    except Exception:
        print('timed out')
        if errQueue.full():
            error = errQueue.get()
            print(error.error)
            return False

    if isinstance(fields, list):
        return {
            field: getattr(message, field, 'Not found')
            for field in fields
        }

    queue1.put('stop')
    try:
        stopped = queue2.get(timeout=1)
        if stopped == 'stop':
            print('{} stopped'.format(cls.__name__))
    except Exception:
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

    message = Message(uuid, rawMessage, errQueue)

    pprint(run(DecryptSMIME, message, config, ['rsa_decrypted']))
    pprint(run(DecryptEC, message, config, ['ec_decrypted']))
    pprint(run(Enrich, message, config,
               [v.strip() for v in config['Enrich']['plugins'].split(',')]))

    # validator = Validate(decrypterEC.outQueue, config=config)
