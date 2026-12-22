"""AUTO groups selected at worker start."""
import os
KEYS=("quests","notices","build","hammer","training","commanders","tavern","care","alliance")
def validate(value):
    if value is None:
        return list(KEYS)
    if (not isinstance(value,list) or not value or len(value)>len(KEYS)
        or any(type(k)!=str or k not in KEYS for k in value) or len(set(value))!=len(value)):
        raise ValueError("invalid AUTO selection")
    return [k for k in KEYS if k in value]
def current():
    value=os.getenv("ROKBOT_FEATURES")
    return set(validate(value.split(",") if value is not None else None))
