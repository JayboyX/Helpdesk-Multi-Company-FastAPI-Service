# app/app_config.py

import os
from dotenv import dotenv_values

env_cache = {}

def get_env_config(company: str):
    if company in env_cache:
        return env_cache[company]

    env_path = f".env.{company.lower()}"
    if not os.path.exists(env_path):
        raise FileNotFoundError(f"Environment file not found: {env_path}")

    config = dotenv_values(env_path)
    env_cache[company] = config
    return config
