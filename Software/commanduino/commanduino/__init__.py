"""
Custom library designed to interface with Arduino hardware, allowing for control of the boards via Python.

.. moduleauthor:: Jonathan Grizou <Jonathan.Grizou@gla.ac.uk>

"""
import logging

from .commandhandler import CommandHandler, SerialCommandHandler
from .commandmanager import CommandManager
from .lock import Lock

logging.getLogger(__name__).addHandler(logging.NullHandler())
