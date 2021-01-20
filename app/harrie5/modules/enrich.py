from app.harrie5.utils.magic import rewrite_key
import queue
from typing import Union
from app.harrie5.model import Message
import logging
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.plugins import plugins


class Enrich(HarrieThread):
    def __init__(self, cls: Message, inQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        # Load only the configured plugins into self.transformers
        # this also implies transformers are executed in the order
        # they are listed in config (in python3)
        self.transformers = {}
        for name in cls.getFields('enrich_plugins'):
            if name in plugins.transformers:
                self.transformers[name] = plugins.transformers[name]
            else:
                logging.warning('Transformer {} not found in plugins'.format(name))
        logging.debug('Running with enrichment plugins: {}'.format(', '.join(self.transformers.keys())))
        self.start()

    def process(self, message: Message):
        """Apply transformers on the message"""
        for name, plug in self.transformers.items():
            logging.debug('msg#{} transform {}'.format(message.uuid, name))
            args = []
            for arg in plug.transformArgs():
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
                if getattr(message, key, None) is not None:
                    logging.debug('Overwriting {} property'.format(key))
                setattr(message, key, value)
