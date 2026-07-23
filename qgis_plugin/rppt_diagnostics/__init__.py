def classFactory(iface):
    from .rppt_plugin import RPPTPlugin
    return RPPTPlugin(iface)
