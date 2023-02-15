from typing import Union
import queue
import logging
from app.harrie5.models.databasecollection import DatabaseCollection
from app.harrie5.modules.thread import HarrieThread


class Collector(HarrieThread):
    def __init__(
        self,
        collection_class: DatabaseCollection,
        error_queue: Union[queue.Queue, None],
        in_queue: Union[queue.Queue, None],
        result_queue: Union[queue.Queue, None],
    ):
        super().__init__(
            in_queue=in_queue, loop_function=self.check_collections, loop_timeout=0.2, error_queue=error_queue
        )
        self.collection_class = collection_class
        self.result_queue = result_queue
        self.collections = []
        self.start()

    # We specified a more concrete name - pylint: disable=arguments-differ
    def process(self, collection: DatabaseCollection):
        if not collection in self.collections:
            self.collections.append(collection)

    def check_collections(self):
        finished_collections = []
        for collection in self.collections:
            done = True
            failed = False
            for row in collection.rows:
                if row.get_failed():
                    failed = True
                    break
                if row.get_busy():
                    done = False
                    break
            if done:
                finished_collections.append(collection)
                if failed:
                    notifications = {}
                    for row in collection.rows:
                        if row.get_failed() and row.notification:
                            notifications[row.uuid] = row.notification
                    if not collection.notification:
                        collection.notification = notifications
                    logging.debug('Collection failed %s#%s', collection.__class__.__name__, collection.uuid)
                    # pylint: disable=line-too-long
                    self.error_queue.put(
                        collection
                    )  # This explicitly doesn't use collection.error("reason") because that would cause the post not to contain any data
                else:
                    logging.debug('Collection completed %s#%s', collection.__class__.__name__, collection.uuid)
                    self.result_queue.put(collection)
        for collection in finished_collections:
            self.collections.remove(collection)
