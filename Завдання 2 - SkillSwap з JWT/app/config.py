import os

SECRET_KEY = os.getenv("SKILLSWAP_SECRET_KEY", "dev-secret-change-me-7f3a9c1e5b2d4f60a8e1")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
