OWNER_STATUS_FREE = "free"
OWNER_STATUS_BUSY = "busy"
OWNER_STATUS_DND = "do_not_disturb"

OWNER_STATUSES = {
    OWNER_STATUS_FREE,
    OWNER_STATUS_BUSY,
    OWNER_STATUS_DND,
}

OWNER_STATUS_ALIASES = {
    "free": OWNER_STATUS_FREE,
    "busy": OWNER_STATUS_BUSY,
    "dnd": OWNER_STATUS_DND,
    "do_not_disturb": OWNER_STATUS_DND,
}

TONES = {"neutral", "friendly", "cold", "chaotic"}

