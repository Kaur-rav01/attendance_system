# """config.py — App settings loaded from .env"""

# from functools import lru_cache
# from pydantic_settings import BaseSettings


# class Settings(BaseSettings):
#     # Database
#     database_url: str

#     # Security
#     secret_key: str = "change-me-in-production"
#     algorithm: str = "HS256"
#     access_token_expire_minutes: int = 480

#     # Encryption
#     encryption_key: str = ""

#     # App
#     app_env: str = "development"
#     institution_name: str = "My College"

#     # LBPH
#     lbph_radius: int = 1
#     lbph_neighbors: int = 8
#     lbph_grid_x: int = 8
#     lbph_grid_y: int = 8
#     lbph_confidence_threshold: float = 80.0

#     # CNN
#     cnn_model_name: str = "buffalo_l"
#     cnn_gpu_id: int = -1
#     cnn_similarity_threshold: float = 0.5

#     # Attendance
#     attendance_confidence_threshold: float = 75.0

#     class Config:
#         env_file = ".env"
#         extra = "ignore"


# @lru_cache
# def get_settings() -> Settings:
#     return Settings()
"""config.py — App settings loaded from .env"""

# from functools import lru_cache
# from pydantic_settings import BaseSettings


# class Settings(BaseSettings):
#     # Database
#     database_url: str

#     # Security
#     secret_key: str = "change-me-in-production"
#     algorithm: str = "HS256"
#     access_token_expire_minutes: int = 480

#     # Encryption
#     encryption_key: str = ""

#     # App
#     app_env: str = "development"
#     institution_name: str = "My College"

#     # LBPH
#     lbph_radius: int = 1
#     lbph_neighbors: int = 8
#     lbph_grid_x: int = 8
#     lbph_grid_y: int = 8
#     lbph_confidence_threshold: float = 80.0

#     # CNN
#     cnn_model_name: str = "buffalo_l"
#     cnn_gpu_id: int = -1
#     cnn_similarity_threshold: float = 0.50   # 0.0–1.0 cosine similarity

#     # Attendance
#     attendance_confidence_threshold: float = 75.0

#     class Config:
#         env_file = ".env"
#         extra = "ignore"


# @lru_cache
# def get_settings() -> Settings:
#     return Settings()

from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # Database
    database_url: str = Field(..., env="DATABASE_URL")

    # Security
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # Encryption
    encryption_key: str = ""

    # App
    app_env: str = "development"
    institution_name: str = "My College"

    # LBPH
    lbph_radius: int = 1
    lbph_neighbors: int = 8
    lbph_grid_x: int = 8
    lbph_grid_y: int = 8
    lbph_confidence_threshold: float = 80.0

    # CNN
    cnn_model_name: str = "buffalo_l"
    cnn_gpu_id: int = -1
    cnn_similarity_threshold: float = 0.50

    # Attendance
    attendance_confidence_threshold: float = 75.0

    class Config:
        env_file = ".env"
        extra = "ignore"

@lru_cache
def get_settings() -> Settings:
    return Settings()
