from typing import List
from app.harrie5.model import Message
from datetime import datetime
import logging
import queue
import json

from app.harrie5.modules.thread import HarrieThread

from app.harrie5.utils.api import HarrieSession


class Notify(HarrieThread):
    def __init__(self, cls: Message, inQueues: List[queue.Queue]):
        """Notify thread does not have/use outQueue, it posts data to
        harrie-4. It can have multiple inQueue's
        """
        super().__init__()
        self.queues = inQueues
        self.session = HarrieSession()
        self.api_sync = cls.config['api_post_sync']
        try:
            self.api_notification = cls.config['api_post_notification']
        except KeyError:
            self.api_notification = None
        self.start()

    def process(self, message: Message):
        retVal = self.session.post(self.api_sync.format(id=message.uuid))
        if not retVal['success']:
            msg = 'Syncing unsuccesful for message #{}'.format(message.uuid)
            raise Exception(msg)
        if message.notification and self.api_notification is not None:
            notification_content = {
                'message' : message.notification,
                'year_of_birth' : message.ec_decrypted['date_of_birth'],
                'surname': message.ec_decrypted['surname'],
                'note': message.ec_decrypted['note'],
            }

            notification = {
                "registrant": message.registrant,
                "datetime": datetime.now().replace(tzinfo=datetime.now().astimezone().tzinfo).isoformat(timespec='seconds'),
                "message": json.dumps(notification_content),
                "source": message.source,
                "source_row": message.row_number,
                "source_filename": message.filename,
                "source_submitted_at": message.datetime
            }
            retVal = self.session.post(self.api_notification, json=notification)

    def run(self):
        """Notify uses a different run loop, it can receive work
        from multiple queues
        """
        while True:
            # Use a copy of queues, as stopped queues will be removed.
            for currentQueue in self.queues[:]:
                try:
                    # Get message from queue with a max timeout.
                    # The timeout will prevent the thread from hammering the CPU.
                    message = currentQueue.get(timeout=0.5)
                    if message == 'stop':
                        self.queues.remove(currentQueue)
                        logging.debug('Removing stopped queue')
                        continue
                    logging.debug('Processing msg#{}'.format(message.uuid))
                    try:
                        self.processing(message.uuid)
                        self.process(message)
                    except Exception as ex:
                        if message.error:
                            # This message already was in error. can't put it
                            # back on the error queue. now what?
                            logging.warning(
                                ('While processing failed msg#{} ' 'an exception occurred').format(message.uuid)
                            )
                        else:
                            message.error = str(ex)
                    finally:
                        self.work_done(message.uuid)
                        currentQueue.task_done()
                except queue.Empty:
                    # Nothing to do on this queue
                    pass
            if len(self.queues) == 0:
                # When we reach this point all queues are stopped
                # no need to go on.
                break
