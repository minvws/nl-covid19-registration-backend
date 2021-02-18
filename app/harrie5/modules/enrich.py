import queue
from typing import Union
import logging
from app.harrie5.utils.magic import rewrite_key
from app.harrie5.model import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.plugins import Plugins


class Enrich(HarrieThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        # Load only the configured plugins into self.transformers
        # this also implies transformers are executed in the order
        # they are listed in config (in python3)
        self.transformers = {}
        for name in cls.get_fields('enrich_plugins'):
            if name in Plugins.transformers:  # pylint: disable=unsupported-membership-test
                self.transformers[name] = Plugins.transformers[name]  # pylint: disable=unsubscriptable-object
            else:
                logging.warning('Transformer %s not found in plugins', name)
        logging.debug('Running with enrichment plugins: %s', ', '.join(self.transformers.keys()))
        self.start()

    def process(self, message: Message):
        """Apply transformers on the message"""
        for name, plug in self.transformers.items():
            logging.debug('msg#%s transform %s', message.uuid, name)
            args = []
            for arg in plug.transformargs():
                if any(v in arg for v in '.['):
                    # This is a special case, call transform using
                    # rewrite_key and continue
                    rewrite_key(arg, message.ec_decrypted, plug.transform)
                    continue
                val = getattr(message, arg, '')
                if isinstance(val, bytes):
                    val = val.decode()
                args.append(
                    val,
                )
            for key, value in plug.transform(*args).items():
                if key in message.ec_decrypted:
                    logging.debug('Overwriting %s property', key)
                message.ec_decrypted[key] = value
