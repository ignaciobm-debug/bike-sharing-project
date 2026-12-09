"""Authenticated local REST API. Start from project/: uvicorn deploy.api:app."""
import os, secrets, logging
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, StrictInt, StrictStr
from .serving import predict, resources, RequestError

app=FastAPI(title='Bike Sharing Demand API',version='1.0',description='Historical, system-wide forecast; not a current operational service.')
log=logging.getLogger(__name__)
class Request(BaseModel):
    model_config=ConfigDict(extra='forbid')
    date: StrictStr
    hour: StrictInt

@app.get('/health')
def health():
    try:
        _,card,_=resources()
        return {'status':'ok','model_version':card['model_version']}
    except Exception:
        log.exception('Model health failed')
        raise HTTPException(503,'Model unavailable')

@app.post('/predict')
def predict_request(request: Request, x_api_key: str|None=Header(default=None)):
    expected=os.getenv('BIKE_API_KEY')
    if not expected:
        raise HTTPException(503,'API key not configured')
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(401,'Missing or invalid API key')
    try:
        return predict(request.date,request.hour)
    except RequestError as exc:
        raise HTTPException(422,str(exc))
    except Exception:
        log.exception('Prediction failed')
        raise HTTPException(503,'Model unavailable; use approved fallback')
