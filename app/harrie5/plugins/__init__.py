import importlib
import pkgutil

# full list of available plugins
pluginlist = {
    name: importlib.import_module('app.harrie5.plugins.{}'.format(name))
    for _, name, _ in pkgutil.iter_modules(path=['./app/harrie5/plugins'])
    if name[0:2] != '__'
}

# Plugins that have a validate function
validators = {
    name: plugin
    for name, plugin in pluginlist.items() if hasattr(plugin, 'validate')
}

# Plugins that have a transform function
transformers = {
    name: plugin
    for name, plugin in pluginlist.items() if hasattr(plugin, 'transform')
}
