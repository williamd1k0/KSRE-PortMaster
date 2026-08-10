class InvalidID(Exception):
    pass

class InvalidPipe(Exception):
    pass

class Presence:
    def __init__(self, *args, **kwargs):
        pass

    def connect(self, *args, **kwargs):
        return None

    def update(self, *args, **kwargs):
        return None

    def clear(self, *args, **kwargs):
        return None

    def close(self, *args, **kwargs):
        return None
