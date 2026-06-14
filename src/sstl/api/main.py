from fastapi import FastAPI

from sstl.core.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or Settings()
    return FastAPI(title=app_settings.app_name)


app = create_app()
