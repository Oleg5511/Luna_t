import os
import sys
from typing import Optional

from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    if sys.platform.lower() == "win32" or os.name.lower() == "nt":
        from dotenv import load_dotenv
        load_dotenv()
    project_name: str = Field("Payment Service", envalidation_aliasv='PROJECT_NAME')
    project_description: str = Field("Payment Service", validation_alias='PROJECT_DESCRIPTION')
    project_version: str = Field("v1", validation_alias='PROJECT_VERSION')

    base_port: int = Field(default=8000, validation_alias="BASE_PORT")

    is_debug_mode: bool = Field(default=True, validation_alias='IS_DEBUG_MODE')

    postgres_user: str = Field(default='default', validation_alias='POSTGRES_USER')
    postgres_password: str = Field(default='default', validation_alias='POSTGRES_PASSWORD')
    postgres_host: str = Field(default='default', validation_alias='POSTGRES_HOST')
    postgres_port: int = Field(default=5432, validation_alias='POSTGRES_PORT')
    postgres_db: str = Field(default='default', validation_alias='POSTGRES_DB')

    @property
    def database_url(self) -> Optional[PostgresDsn]:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@"
            f"{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    rabbit_user: str = Field(default='admin', validation_alias='RABBITMQ_DEFAULT_USER')
    rabbit_password: str = Field(default='admin', validation_alias='RABBITMQ_DEFAULT_PASS')
    rabbit_host: str = Field(default='localhost', validation_alias='RABBITMQ_HOST')
    rabbit_port: str = Field(default='5672', validation_alias='RABBITMQ_PORT')
    rabbit_max_retries: str = Field(default='3', validation_alias='RABBITMQ_MAX_RETRIES')
    rabbit_retry_delay_ms: str = Field(default='5000', validation_alias='RABBITMQ_RETRY_DELAY_MS')


    @property
    def rabbit_url(self) -> str:
        return (
            f"amqp://{self.rabbit_user}:"
            f"{self.rabbit_password}@"
            f"{self.rabbit_host}:"
            f"{self.rabbit_port}"
        )


settings: Settings | None = None


def get_settings() -> Settings:
    """
    Возвращает глобальные настройки проекта
    """
    global settings

    if not settings:
        settings = Settings()
    return settings
