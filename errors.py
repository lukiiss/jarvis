class AudioError(Exception):
    pass

class NoAPIKeyError(Exception):
    pass

class WrongEnvironmentSettingError(Exception):
    pass

class NoNetworkConnectionError(AudioError):
    pass

class NoPlayerError(AudioError):
    pass

class PathNotFoundError(AudioError):
    pass