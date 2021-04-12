import queue
from typing import Union
import logging
from app.harrie5.models.message import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.plugins import Plugins
from app.harrie5.utils.magic import get_values


class Validate(HarrieThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        # Load only the configured plugins into self.validators
        # this also implies validators are executed in the order
        # they are listed in config (in python3)
        self.validators = {}
        for name in cls.get_fields('validate_plugins'):
            if name in Plugins.validators:  # pylint: disable=unsupported-membership-test
                self.validators[name] = Plugins.validators[name]  # pylint: disable=unsubscriptable-object
            else:
                logging.warning('Validator %s not found in plugins', name)
        logging.debug('Running with validation plugins: %s', ', '.join(self.validators.keys()))
        self.start()

    def process(self, message: Message):
        """Apply validators on the message"""
        for name, plug in self.validators.items():
            logging.debug('msg#%s validation %s', message.uuid, name)
            args = []
            for arg in plug.validateargs():
                if any(v in arg for v in '.['):
                    #
                    # This is a special case, user get_values to find all and
                    # run validate on every value found.
                    #
                    validated_list = (plug.validate(v) for v in get_values(arg, message.ec_decrypted))
                    logging.debug('Validations through magic.get_values %s', validated_list)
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
