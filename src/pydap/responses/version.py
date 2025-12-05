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
        """Initialize the response with the dataset."""
        self.dataset = dataset

    def __call__(self, environ, start_response):
        """Handle the WSGI call and return version information."""
        info = {
            'version': self.__version__,
            'dap': __dap__,
            'python': sys.version,
        }
        body = dumps(info)
        response = Response(
            body=body,
            content_type='application/json',
        )
        return response(environ, start_response)
