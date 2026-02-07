import logging


class LoggerMixin:
    @property
    def logger(self):
        # Lazy evaluation - creates logger when first accessed
        name = f"{self.__class__.__module__}.{self.__class__.__name__}"
        return logging.getLogger(name)
