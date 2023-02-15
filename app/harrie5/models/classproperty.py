class classproperty:  # pylint: disable=invalid-name, too-few-public-methods
    """Decorator that allows us to set a class property getter"""

    def __init__(self, fget):
        self.fget = fget

    def __get__(self, owner_self, owner_cls):
        return self.fget(owner_cls)
