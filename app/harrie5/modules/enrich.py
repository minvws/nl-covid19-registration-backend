import queue
from typing import Union
import logging
from app.harrie5.utils.magic import rewrite_key
from app.harrie5.models.message import Message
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
                if value is None and key in message.ec_decrypted and message.ec_decrypted[key] != '':
                    logging.debug('Transformed value is None. We will be using the original value.')
                    continue

                if key in message.ec_decrypted:
                    logging.debug('Overwriting %s property', key)
                message.ec_decrypted[key] = value
                
                # Fixed double plugin key write with one None value, with a value not none check:
                # We retrieve year_of_birth for bescas & no-opt-in using year_of_birth plugin
                # However, we also try to validate with bsn... but this returns an empty dict for bescas & no-opt-in
                # Regardless, we overwrite the key.... from maybe some year_of_birth to none iff bsn transform 
                # occurs after the year_of_birth.

