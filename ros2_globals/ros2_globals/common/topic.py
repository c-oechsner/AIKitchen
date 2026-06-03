import enum

class ENV_SERVICES(enum.Enum):
    STATUS = '/environment/status'

class ENV_TOPICS(enum.Enum):
    EXECUTE = '/environment/execute'
    CHANGE = '/environment/change'
    UPDATE = '/environment/update'

class SCHEDULER_TOPICS(enum.Enum):
    ENQUEUE = '/scheduler/enqueue'

class SCHEDULER_SERVICES(enum.Enum):
    GET_QUEUE = '/scheduler/get_queue'

class INTERACTION_TOPICS(enum.Enum):
    REQUEST = '/interaction/request'
    INPUT = '/interaction/input'
