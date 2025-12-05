"""pydap error response.

pydap will capture exceptions returned by the system and return them properly
formated as a DAP error response.

"""

from io import StringIO
from traceback import print_exception

from webob import Response

from ..lib import __version__, encode


class ErrorResponse(object):
    """A specialized response for errors.

    This is a special response used when an exception is captured and passed to
    the user as an Opendap error message:

    """

    def __init__(self, info):
        """Initialize the error response with exception info."""
        self.info = info

    def __call__(self, environ, start_response):
        """Generate the error response in DAP format."""
        # Create a buffer to capture the error output
        buffer = StringIO()
        
        # Write the DAP error header
        buffer.write("Error {\n")
        buffer.write("    code = -1;\n")
        buffer.write("    message = \"%s\";\n" % str(self.info))
        buffer.write("};\n")
        
        # Add the traceback if available
        if hasattr(self.info, '__traceback__'):
            buffer.write("\n")
            print_exception(
                type(self.info),
                self.info,
                self.info.__traceback__,
                file=buffer
            )
        
        # Create and return the response
        response = Response(
            body=buffer.getvalue(),
            status=500,
            content_type="text/plain",
            charset="utf-8"
        )
        return response(environ, start_response)
