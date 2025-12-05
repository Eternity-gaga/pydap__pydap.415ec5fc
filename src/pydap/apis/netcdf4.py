import logging

from netCDF4 import Dataset

from ..handlers.lib import BaseHandler
from ..server.devel import LocalTestServer

_logger = logging.getLogger(__name__)

_private_atts = ["server"]


class NetCDF(Dataset):

    def __init__(self, dataset, *args, **kwargs):
        """Initialize the NetCDF wrapper around a Dataset"""
        super().__init__(dataset, *args, **kwargs)
        object.__setattr__(self, 'server', None)

    def __setattr__(self, name, value):
        """Set attribute, handling private attributes specially"""
        if name in _private_atts:
            object.__setattr__(self, name, value)
        else:
            super().__setattr__(name, value)

    def __getattr__(self, name):
        """Get attribute, handling private attributes specially"""
        if name in _private_atts:
            return object.__getattribute__(self, name)
        return super().__getattribute__(name)

    def __delattr__(self, name):
        """Delete attribute, handling private attributes specially"""
        if name in _private_atts:
            object.__delattr__(self, name)
        else:
            super().__delattr__(name)

    def close(self):
        """Close the NetCDF dataset"""
        super().close()
        if hasattr(self, 'server') and self.server is not None:
            self.server.shutdown()
            self.server = None
