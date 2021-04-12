import time
from typing import Tuple
from datetime import datetime


class Runtime:
    """Record the runtime of an action"""

    def __init__(self, source: str):
        self._start = time.time_ns()
        self.created_at = datetime.now()
        self.source = source
        self.runtime = 0

    def stop(self) -> None:
        self.runtime = time.time_ns() - self._start

    def values(self) -> Tuple[str, int]:
        return self.source, self.runtime

    def keys(self) -> Tuple[str, str]:
        return 'source', 'runtime'
