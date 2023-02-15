from typing import List
import re
import logging
import queue
import json
from app.harrie5.models.message import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.utils.api import HarrieSession


class Notify(HarrieThread):
    def __init__(self, cls: Message, in_queues: List[queue.Queue]):
        """Notify thread does not have/use out_queue, it posts data to
        harrie-4. It can have multiple in_queue's
        """
        super().__init__()
        self.queues = in_queues
        self.session = HarrieSession()
        self.api_sync = cls.config['api_post_sync']
        self.cls = cls
        try:
            self.api_notification = cls.config['api_post_notification']
        except KeyError:
            self.api_notification = None
        self.start()

    def process(self, message: Message):
        if message.sync:  # Not everything should be synced
            ret_val = self.session.post(self.api_sync.format(id=message.uuid))
            if not ret_val['success']:
                msg = 'Syncing unsuccesful for message #{}'.format(message.uuid)
                raise Exception(msg)
            if message.notification and self.api_notification is not None:

                # The notification might contain a full HTML page. (Coming from external services)
                # Workaround here is to grab the title with the error information
                # TODO: Might be better to catch earlier
                title = re.findall(r'<title>(.*?)</title>', message.notification)
                if title:
                    message.notification = title[0]

                notification_content = {
                    'message': message.notification,
                    'year_of_birth': message.ec_decrypted['date_of_birth'],
                    'surname': message.ec_decrypted['surname'],
                    'note': message.ec_decrypted['note'],
                }

                notification = {
                    "registrant": message.registrant,
                    "datetime": message.datetime,
                    "message": json.dumps(notification_content),
                    "source": message.source,
                    "source_row": message.row_number,
                    "source_filename": message.filename,
                    "source_submitted_at": message.datetime,
                }
                ret_val = self.session.post(self.api_notification, json=notification)

    def run(self):
        """Notify uses a different run loop, it can receive work
        from multiple queues
        """
        while not self.stop_event.is_set():
            # Use a copy of queues, as stopped queues will be removed.
            for currentqueue in self.queues[:]:
                try:
                    # Get message from queue with a max timeout.
                    # The timeout will prevent the thread from hammering the CPU.
                    message = currentqueue.get(timeout=0.5)
                    if message == 'stop':
                        self.queues.remove(currentqueue)
                        logging.debug('Removing stopped queue')
                        continue
                    logging.debug('Processing msg#%s', message.uuid)
                    try:
                        message.set_processing(self.name)
                        self.process(message)
                    except Exception as ex:  # pylint: disable=broad-except
                        if message.error:
                            # This message already was in error. can't put it
                            # back on the error queue. now what?
                            logging.warning(
                                'While processing failed msg#%s ' 'the following exception occured: %s',
                                message.uuid,
                                str(ex),
                            )
                        else:
                            message.error = ex
                            if message.error_queue:
                                message.error_queue.put(message)
                    finally:
                        message.set_done()
                        currentqueue.task_done()
                except queue.Empty:
                    # Nothing to do on this queue
                    pass
            if len(self.queues) == 0:
                # When we reach this point all queues are stopped
                # no need to go on.
                break
