import queue
from typing import Union
from app.harrie5.model import Message
from app.harrie5.modules.thread import HarrieThread


class Debug(HarrieThread):  # pylint: disable=too-many-instance-attributes, too-few-public-methods
    def __init__(self, _cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None,
                 error_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        self.error_queue = error_queue
        self.start()

    def process(self, message: Message):
        print("---- MESSAGE [{}] ----".format(message.uuid))
        if message.extra_fields is not None:
            for name in message.extra_fields:
                print("EXT {} = {}".format(name, message.extra_fields[name]))
        if message.ec_decrypted is not None:
            for name in message.ec_decrypted:
                print("ECD {} = {}".format(name, message.ec_decrypted[name]))
        if message.rsa_decrypted is not None:
            for name in message.rsa_decrypted:
                print("RSA {} = {}".format(name, message.rsa_decrypted[name]))
        if message.payload is not None:
            for name in message.payload:
                print("PAY {} = {}".format(name, message.payload[name]))
        print("")
