
import logging
from .thread import Thread
from ..plugins import transformers


class Enrich(Thread):
    def __init__(self, inQueue, outQueue=None, config=None):
        super().__init__(inQueue, outQueue, config=config)
        # Load only the configured plugins into self.transformers
        # this also implies transformers are executed in the order
        # they are listed in config (in python3)
        self.transformers = {}
        for name in [v.strip() for v in self.config['plugins'].split(',')]:
            if name in transformers:
                self.transformers[name] = transformers[name]
            else:
                logging.warning(
                    'Transformer {} not found in plugins'.format(name))
        logging.debug('Running with enrichment plugins: {}'.format(
            ', '.join(self.transformers.keys())))
        self.start()

    def process(self, message):
        """Apply transformers on the message
        """
        for name, plug in self.transformers.items():
            logging.debug('msg#{} transform {}'.format(message.uuid, name))
            args = []
            for arg in plug.transformArgs():
                val = getattr(message, arg, '')
                if isinstance(val, bytes):
                    val = val.decode()
                args.append(val, )
            for key, value in plug.transform(*args).items():
                if not getattr(message, key, None) is None:
                    logging.debug('Overwriting {} property'.format(key))
                setattr(message, key, value)
