from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./gbp_posts.db"
    api_key: str = "change-this-to-a-random-secret"
    default_post_time: str = "09:00"
    max_retries: int = 3
    image_width: int = 720
    image_height: int = 720
    default_accent_color: str = "#D4645C"

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/auth/callback"

    class Config:
        env_file = ".env"


settings = Settings()
