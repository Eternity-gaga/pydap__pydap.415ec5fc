"""HTML DAP response

This is a simple HTML response that allows that to be analysed on the browser.
The user can select a subset of the data and download in different formats.

"""

from jinja2 import ChoiceLoader, Environment, PackageLoader
from requests.utils import unquote
from webob import Response
from webob.dec import wsgify
from webob.exc import HTTPSeeOther

from ...lib import __version__
from ..lib import BaseResponse


class HTMLResponse(BaseResponse):
    """A simple HTML response for browsing and downloading data."""

    __version__ = __version__

    @wsgify
    def __call__(self, req):
        # if request is a post we should redict to ASCII response
        if req.method == "POST":
            return self.redirect(req)

        # check if the server has specified a render environment; if it has,
        # make a copy and add our loaders to it
        if "pydap.jinja2.environment" in req.environ:
            env = req.environ["pydap.jinja2.environment"].overlay()
            env.loader = ChoiceLoader(
                [loader for loader in [env.loader] + self.loaders if loader]
            )
        else:
            env = Environment(loader=ChoiceLoader(self.loaders))

        env.filters["unquote"] = unquote
        template = env.get_template("html.html")

        tokens = req.path_info.split("/")[1:]
        breadcrumbs = [
            {
                "url": "/".join([req.application_url] + tokens[: i + 1]),
                "title": token,
            }
            for i, token in enumerate(tokens)
            if token
        ]

        context = {
            "root": req.application_url,
            "location": req.path_url,
            "breadcrumbs": breadcrumbs,
            "dataset": self.dataset,
            "dataurl": req.path_url.replace(".html", ""),
            "version": __version__,
        }

        return Response(body=template.render(context), headers=self.headers)
