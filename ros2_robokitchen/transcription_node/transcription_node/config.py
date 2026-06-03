class Config:

    # values are largely determined by trial and error
    __conf = {
        "TIMEOUT_IN_SEC": 10,
        "MAX_SILENCE": 1.3,
        "MIN_CI95_POWER": 30,
        "SILENCE_CI95_POWER_THRESHOLD": 50,
        "SILENCE_POWER_THRESHOLD": 170,  # 60 without fans, how loud noises have to be to consider them interesting
        "SPEAKER_THRESHOLD": 0.26,  # in rad, if a speaker is detected more than x rad away turn there
        "CONFIRM_THRESHOLD": 1.6,  # ~120°, if a speaker is more than x rad away look if there is really one
        "MEDIAPIPE_TOLERANCE": 43,  # pixel, if the person is only x pixel from the center don't turn
        "EYE_MOVEMENT_THRESHOLD": 5,  # pixel, if the person is only x pixels from the center don't move the eye
        "EYE_SLIGHT_NUDGE": 8,  # correction of eye-x-position do to offset from camera
        "EYE_MOVEMENT_MAX": 90,  # if the person is more than x pixels away move eye to furthest position
        "ROBOT_STEP_SIZE_VERTICAL": 0.04,  # size of single y-adjustment of robot head
        "ROBOT_TURN_SPEEDUP": 2.2,  # how fast does robot move in x-direction
        "ROBOT_TURN_DAMPENING": 1950,  # dampens movement speed for small distances
        "Y_DISTANCE_DECREASE": -50,  # correction of y distance due to offset of camera from face
        "BASE_POSITION": [
            1.2,
            0.3,
        ],  # where the robot should look if nothing interesting happens
        "RETURN_TO_BASE_TIMER": 10,  # if nothing happens for x seconds go to base position
        "BLINK_INTERVAL_MIN": 1,  # seconds, int, smallest possible time between two blinks
        "BLINK_INTERVAL_MAX": 10,  # seconds, int, largest possible time between two blinks
        "DOA_RESPEAKER": True,  # if True use DOA from Respeaker, if False use own implementation
        "IMAGE_SIZE_LOGGER": (
            960,
            540,
        ),  # how large are the images used for detecting people
        "LOG_PATH": "./src/people_recognizer/logs",  # where to save log files relative to catkin_ws
        "BLOCKED_COOL_DOWN_IN_MINUTES": 0.1,  # minutes, how long is a person blocked for conversation after declining
        "BLOCKING_DISTANCE_THRESHOLD": 150,  # pixels, people closer than x are considered to be the same TODO: Tune
        "RESET_RATE_FACERECOGNITION": 3,  # frames, after how many frames do we run face recognition
        "FACE_RECOGNITION_SMALL": False,  # if True use small model for face recognition
        "SCALING_FACTOR_FACE_RECOGNITION": 0.75,  # How much are faces downscaled for face recognition, 1 -> no scaling
        "PADDING_FACES": 40,  # pixels, x pixels are added around a new face for saving
        "EMBEDDING_JITTERS": 10,  # int, higher values increase recognition accuracy, but linear complexity increase
        "FACE_COMPARISON_TOLERANCE": 0.65,  # Float, how strict is the face recognition when comparing to known faces
        "MP_BOUNDING_BOX_RESET_RATE": 1,  # frames, how many frames are skipped between mediapipe trackings
        "MEDIAPIPE_DETECTION_CONFIDENCE": 0.625,  # How confident does mediapipe have to be to detect a pose
        "MEDIAPIPE_TRACK_CONFIDENCE": 0.4,  # How confident does mp have to be to track a pose
        "MEDIAPIPE_NUM_PERSONS": 4,  # How many persons should mp look for
        "FACEMESH_LIPS": frozenset(
            [
                (61, 146),
                (146, 91),
                (91, 181),
                (181, 84),
                (84, 17),
                (17, 314),
                (314, 405),
                (405, 321),
                (321, 375),
                (375, 291),
                (61, 185),
                (185, 40),
                (40, 39),
                (39, 37),
                (37, 0),
                (0, 267),
                (267, 269),
                (269, 270),
                (270, 409),
                (409, 291),
                (78, 95),
                (95, 88),
                (88, 178),
                (178, 87),
                (87, 14),
                (14, 317),
                (317, 402),
                (402, 318),
                (318, 324),
                (324, 308),
                (78, 191),
                (191, 80),
                (80, 81),
                (81, 82),
                (82, 13),
                (13, 312),
                (312, 311),
                (311, 310),
                (310, 415),
                (415, 308),
            ]
        ),  # These edges belong to the lips in mp face meshes
        "SHOULDER_POINTS": frozenset(
            [(12, 11), (11, 12)]
        ),  # These edges indicate the shoulders in mp pose detection
        "IMAGE_TOPIC": "/camera/color/image_raw",  # for mediapipe, use "/kinect2/hd/image_color" for kinect2
        "RESPEAKER_VENDOR": 0x2886,  # Constants describing our Respeaker device
        "REPEAKER_PRODUCT_ID": 0x0018,  # Constants describing our Respeaker device
        "MIC_IDX": 0,  # Which mic is the Respeaker, set on runtime (currently multiple times :( )
        "VAD_INITIAL_THRESHOLD": 0.17,  # How many samples have to contain voice for the VAD to say there is now speech
        "VAD_THRESHOLD": 0.3,  # How many samples have to contain voice for the VAD to say there is still speech
        "NEMO_THRESHOLD": 0.7,  # Describes the sensitivity of the VAD model
        "NEMO_WINDOW_SIZE": 0.5,  # Seconds, how long are the intervals the VAD model looks at
        "SPEECH_THRESHOLD": 0.9,  # Which probability for speech is considered to be speech
        "AUDIO_STEP_SIZE": 0.025,  # Predetermined by Respeaker hardware
        "NORMALIZE_BEFORE_VAD": True,  # Bool, whether to normalize the audio to the same max value before VAD
        "RESPONSE_TIMEOUT": 15,  # in s, how long to wait after the robot has talked before processing audio, to prevent the robot hearing itself
        "SENTENCE_SIMILARITY_THRESHOLD": 0.56,  # how similar a transcription has to be to what the robot said to exclude them from processing
        "CONFIRM_SENTENCE_SIMILARITY_REDUCTION": 0.2,  # different similarity threshold for confirmation stage
        "NOISE_REDUCTION_POWER": 0.6,  # how strong noise reduction is applied to the recorded audio
        "AUDIO_THRESHOLD_EMA": 0.06,  # exponential moving average smoothing factor for audio theshold
        "TALK_TIMEOUT": 2,  # in s, how long the robot will not talk or listen after it has talked
        "NEW_USER_DISTANCE_THRESHOLD": 135,  # distance between face embeddings to be considered a new user
        "DONT_SWITCH_TIMER": 1,  # in s, how long to wait on a user that is no longer visible before switching to a different user
        "EYE_MOVEMENT_INTERVAL": 0.2,  # in s, how long to wait between eye movements to prevent jitter
        "EYE_Y_DECREASE": 15,  # additional bump to eye y position to look user in the eyes
        "TARGET_DISTANCE_TOLERANCE": 0.11,  # how close the target is considered a hit
        "SPEAKING_RADIUS": 60,  # radius in which speaking is not tracked because user is visible
        "HAS_SPEAKER_TIMEOUT": 2,  # timeout for which we still consider someone talking if they are quiet
        "LOGGING_SPEAKER_PROB": 0.25,  # threshold for voice activity probability to log someone as speaking
    }

    # Only keys in this list allow changing the value
    __settable = ["MIC_IDX"]

    @staticmethod
    def get(name):
        try:
            return Config.__conf[name]
        except KeyError:
            return None

    @staticmethod
    def set(name, value):
        if name not in Config.__settable:
            return
        try:
            Config.__conf[name] = value
        except KeyError:
            return

    def __getitem__(self, item_name):
        return Config.get(item_name)

    def __setitem__(self, key, value):
        Config.set(key, value)
