class AudioError(Exception):
    pass

class PathNotFoundError(AudioError):
    pass

class NoAPIKeyError(Exception):
    pass

class NoPlayerError(Exception):
    pass

class WrongEnvironmentSettingError(AudioError):
    pass