from decouple import config

_env = config("DJANGO_ENV", default="development")
if _env == "production":
    from .production import *
else:
    from .development import *
