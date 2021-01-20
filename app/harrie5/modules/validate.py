import queue
from typing import Union
from app.harrie5.model import Message
import logging
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.plugins import plugins
from app.harrie5.utils.magic import get_values


class Validate(HarrieThread):
    def __init__(self, cls: Message, inQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        # Load only the configured plugins into self.validators
        # this also implies validators are executed in the order
        # they are listed in config (in python3)
        self.validators = {}
        for name in cls.getFields('validate_plugins'):
            if name in plugins.validators:
                self.validators[name] = plugins.validators[name]
            else:
                logging.warning('Validator {} not found in plugins'.format(name))
        logging.debug('Running with validation plugins: {}'.format(', '.join(self.validators.keys())))
        self.start()

    def process(self, message: Message):
        """Apply validators on the message"""
        for name, plug in self.validators.items():
            logging.debug('msg#{} validation {}'.format(message.uuid, name))
            args = []
            for arg in plug.validateArgs():
                if any(v in arg for v in '.['):
                    #
                    # This is a special case, user get_values to find all and
                    # run validate on every value found.
                    #
                    validated_list = (plug.validate(v) for v in get_values(arg, message.ec_decrypted))
                    logging.debug(f'Validations through magic.get_values {validated_list}')
                    #
                    # Only set validated to True if all values are valid
                    #
                    message.validated(name, all(validated_list))
                    continue
                val = getattr(message, arg, '')
                if isinstance(val, bytes):
                    val = val.decode()
                args.append(
                    val,
                )
            message.validated(name, plug.validate(*args))
