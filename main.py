from fastapi import FastAPI , Request 
import os 
from urllib.parse import  urlencode
import httpx
from dotenv import load_dotenv
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from itsdangerous import URLSafeSerializer, BadSignature

load_dotenv()

DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
DISCORD_REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI")
SESSION_SECRET = os.getenv("SESSION_SECRET", "dev-fallback-secret")

app = FastAPI()
serializer = URLSafeSerializer(SESSION_SECRET)

app.mount("/", StaticFiles(directory="static",html=True), name="static")