import importlib
import pkgutil
import logging


class classproperty:  # pylint: disable=invalid-name, too-few-public-methods
    """Decorator that allows us to set a class property getter"""

    def __init__(self, fget):
        self.fget = fget

    def __get__(self, owner_self, owner_cls):
        return self.fget(owner_cls)


class Plugins:
    @classproperty
    def pluginlist(self):
        """Full list of available plugins"""
        ret_list = {}
        for _, name, _ in pkgutil.iter_modules(path=['./app/harrie5/plugins']):
            if not name.startswith(('__', '_', '.')):
                try:
                    ret_list[name] = importlib.import_module('app.harrie5.plugins.{}'.format(name))
                except Exception as exception:  # pylint: disable=broad-except
                    logging.error('While loading plugin %s: %s', name, repr(exception))
        return ret_list

    @classproperty
    def validators(self):
        """Plugins that have a validate function"""
        # pylint: disable=no-member
        return {
            name: plugin for name, plugin in self.pluginlist.items() if hasattr(plugin, 'validate')
        }

    @classproperty
    def transformers(self):
        """Plugins that have a transform function"""
        # pylint: disable=no-member
        return {
            name: plugin for name, plugin in self.pluginlist.items() if hasattr(plugin, 'transform')
        }
