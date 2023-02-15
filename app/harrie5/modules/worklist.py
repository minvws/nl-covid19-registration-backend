import threading
import logging


class Worklist:
    def __init__(self):
        self.items = {}
        self.failed_items = {}
        self.logging = logging.getLogger("worklist")

    def set_processing(self, uuid, thread_name):
        with threading.Lock():
            self.items[uuid] = thread_name

    def set_finished(self, uuid, thread_name):
        with threading.Lock():
            if uuid in self.items:
                if self.items[uuid] == thread_name:
                    self.items[uuid] = None
                else:
                    # pylint: disable=line-too-long
                    self.logging.error(
                        "item %s not owned by %s but by %s, can not set finished", uuid, thread_name, self.items[uuid]
                    )
            else:
                self.logging.error("item %s not in worklist, can not set finished", uuid)

    def set_done(self, uuid):
        with threading.Lock():
            if uuid in self.items:
                del self.items[uuid]
            elif uuid in self.failed_items:
                del self.failed_items[uuid]
            else:
                self.logging.error("item %s not in worklist, can not set done", uuid)

    def set_failed(self, uuid):
        with threading.Lock():
            if uuid in self.items:
                self.failed_items[uuid] = self.items[uuid]
                del self.items[uuid]
            else:
                self.logging.error("item %s not in worklist, can not set failed", uuid)

    def get_busy(self, uuid):
        return uuid in self.items

    def get_failed(self, uuid):
        return uuid in self.failed_items


lists = {}


def get(class_name: str):
    if not class_name in lists:
        with threading.Lock():
            lists[class_name] = Worklist()
    return lists[class_name]


def remove(class_name: str):
    if class_name in lists:
        with threading.Lock():
            del lists[class_name]
