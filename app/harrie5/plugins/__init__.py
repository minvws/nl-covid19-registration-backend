import importlib
import pkgutil
import logging


class classproperty(object):
    """Decorator that allows us to set a class property getter"""

    def __init__(self, fget):
        self.fget = fget

    def __get__(self, owner_self, owner_cls):
        return self.fget(owner_cls)


class plugins:
    @classproperty
    def pluginlist(cls):
        """Full list of available plugins"""
        retList = {}
        for _, name, _ in pkgutil.iter_modules(path=['./app/harrie5/plugins']):
            if not name.startswith(('__', '_', '.')):
                try:
                    retList[name] = importlib.import_module('app.harrie5.plugins.{}'.format(name))
                except Exception as ex:
                    logging.error('While loading plugins: {}'.format(str(ex)))
        return retList

    @classproperty
    def validators(cls):
        """Plugins that have a validate function"""
        return {name: plugin for name, plugin in cls.pluginlist.items() if hasattr(plugin, 'validate')}

    @classproperty
    def transformers(cls):
        """Plugins that have a transform function"""
        return {name: plugin for name, plugin in cls.pluginlist.items() if hasattr(plugin, 'transform')}
