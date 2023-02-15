import queue


def assert_queue_empty(in_queue: queue.Queue) -> None:
    """ Gets an item from the queue if it isn't empty and prints the dict representation of the contained object """
    if not in_queue.empty():
        queue_object = in_queue.get()
        print(vars(queue_object))
        assert False
