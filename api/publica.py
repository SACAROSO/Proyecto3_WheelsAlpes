from fastapi import FastAPI
from api.main import consultar_resenas_conductor

app = FastAPI()

app.add_api_route(
    "/conductores/{documento}/resenas",
    consultar_resenas_conductor,
    methods=["GET"],
)