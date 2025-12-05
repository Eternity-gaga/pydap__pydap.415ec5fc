"""Response with information about pydap version."""

import sys
from json import dumps

from pkg_resources import iter_entry_points
from webob import Response

from ..lib import __dap__, __version__


class VersionResponse(object):
    """A specialized response for debugging.

    This is a special response used to display information about the server.

    """

    __version__ = __version__

    def __init__(self, dataset):
        """Initialize the version response with dataset and version information."""
        self.dataset = dataset
        handlers = {
            ep.name: ep.module_name
            for ep in iter_entry_points("pydap.handler")
        }
    
        self.body = {
            "version": __version__,
            "dap": __dap__,
            "python": sys.version,
            "handlers": handlers,
        }

    def __call__(self, environ, start_response):
        res = Response()
        res.text = str(self.body)
        res.status = "200 OK"
        res.content_type = "application/json"
        res.charset = "utf-8"
        res.headers.add("Content-description", "dods_version")
        res.headers.add("OPeNDAP-Server", "pydap/%s" % __version__)

        return res(environ, start_response)
