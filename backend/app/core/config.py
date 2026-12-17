from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "ZSecurity API"
    DB_USER: str = "zsecurity_app"
    DB_PASSWORD: str = "root"
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_NAME: str = "app"
    DATABASE_URL: str = "mysql+pymysql://zsecurity_app:root@127.0.0.1:3306/app"
    BRONZE_DATABASE_URL: str = "mysql+pymysql://zsecurity_app:root@127.0.0.1:3306/bronze"
    SILVER_DATABASE_URL: str = "mysql+pymysql://zsecurity_app:root@127.0.0.1:3306/silver"
    GOLD_DATABASE_URL: str = "mysql+pymysql://zsecurity_app:root@127.0.0.1:3306/gold"

    JWT_SECRET_KEY: str = "change-this-in-env-for-production-use-long-random-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    LOGIN_RATE_LIMIT: str = "10/minute"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
