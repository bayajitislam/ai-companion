import os

ENV_PATH = ".env"

ENV_KEY_MAP = {
    "google_client_id": "GOOGLE_CLIENT_ID",
    "gemini_api_key": "GEMINI_API_KEY",
    "openai_api_key": "OPENAI_API_KEY",
    "deepseek_api_key": "DEEPSEEK_API_KEY",
    "openrouter_api_key": "OPENROUTER_API_KEY",
    "smtp_host": "SMTP_HOST",
    "smtp_port": "SMTP_PORT",
    "smtp_user": "SMTP_USER",
    "smtp_password": "SMTP_PASSWORD",
    "smtp_from_email": "EMAILS_FROM_EMAIL",
    "cloudinary_cloud_name": "CLOUDINARY_CLOUD_NAME",
    "cloudinary_api_key": "CLOUDINARY_API_KEY",
    "cloudinary_api_secret": "CLOUDINARY_API_SECRET",
}

def update_env_variable(field_name: str, new_val: str) -> bool:
    """Updates an environment variable in the .env file and in the runtime Settings."""
    env_var_name = ENV_KEY_MAP.get(field_name)
    if not env_var_name:
        return False

    lines = []
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()

    found = False
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(f"{env_var_name}=") or stripped.startswith(f"{env_var_name} ="):
            new_lines.append(f"{env_var_name}={new_val}\n")
            found = True
        else:
            new_lines.append(line)

    if not found:
        new_lines.append(f"{env_var_name}={new_val}\n")

    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

    # Update current runtime process environment & settings singleton
    os.environ[env_var_name] = new_val
    from app.core.config import settings
    if hasattr(settings, env_var_name):
        setattr(settings, env_var_name, new_val)

    return True
