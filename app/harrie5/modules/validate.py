
import logging
from .thread import Thread
from ..plugins import validators


class Validate(Thread):
    def __init__(self, inQueue, outQueue=None, config=None):
        super().__init__(inQueue, outQueue, config)
        # Load only the configured plugins into self.validators
        # this also implies validators are executed in the order
        # they are listed in config (in python3)
        self.validators = {}
        for name in [v.strip() for v in self.config['plugins'].split(',')]:
            if name in validators:
                self.validators[name] = validators[name]
            else:
                logging.warn('Validator {} not found in plugins'.format(name))
        logging.debug('Running with validation plugins: {}'.format(
            ', '.join(self.validators.keys())))
        self.start()

    def process(self, message):
        """Apply validators on the message
        """
        for name, plug in self.validators.items():
            logging.debug('msg#{} validation {}'.format(message.uuid, name))
            args = []
            for arg in plug.validateArgs():
                val = getattr(message, arg, '')
                if isinstance(val, bytes):
                    val = val.decode()
                args.append(val, )
            message.validated(name, plug.validate(*args))
