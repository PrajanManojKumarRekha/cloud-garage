"""Sandboxes on a separate worker machine (the Azure sandbox VM): the diagnosis service sends each backend call as a
command through a queue, and the worker runs it on its own Docker engine and replies."""
