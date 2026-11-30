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

@app.get("/auth/discord")
def login_with_discord():
    params = urlencode({
        "client_id": DISCORD_CLIENT_ID,
        "redirect_uri": DISCORD_REDIRECT_URI,
        "response_type": "code",
        "scope": "identify",
    })
    return RedirectResponse(url=f"https://discord.com/oauth2/authorize?{params}")


@app.get("/auth/discord/callback")
async def discord_callback(code: str | None = None):
    if not code:
        return RedirectResponse(url="/login.html")

    async with httpx.AsyncClient() as client:
      
        token_res = await client.post(
            "https://discord.com/api/oauth2/token",
            data={
                "client_id": DISCORD_CLIENT_ID,
                "client_secret": DISCORD_CLIENT_SECRET,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": DISCORD_REDIRECT_URI,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        token_data = token_res.json()
        access_token = token_data.get("access_token")

        if not access_token:
            return {"error": "Failed to get access token", "details": token_data}

        
        user_res = await client.get(
            "https://discord.com/api/v10/users/@me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        discord_user = user_res.json()

    
    avatar_hash = discord_user.get("avatar")
    user_id = discord_user["id"]
    avatar_url = (
        f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.png"
        if avatar_hash
        else "https://cdn.discordapp.com/embed/avatars/0.png"
    )

    session_payload = {
        "id": user_id,
        "username": discord_user["username"],
        "display_name": discord_user.get("global_name") or discord_user["username"],
        "avatar_url": avatar_url,
    }

    signed_cookie = serializer.dumps(session_payload)
    response = RedirectResponse(url="/")
    response.set_cookie(
        key="aizen_user",
        value=signed_cookie,
        httponly=True,
        samesite="lax",
    )
    return response


@app.get("/api/me")
def get_current_user(request: Request):
    cookie = request.cookies.get("aizen_user")
    if not cookie:
        return {"logged_in": False}

    try:
        user_data = serializer.loads(cookie)
        return {"logged_in": True, "user": user_data}
    except BadSignature:
        return {"logged_in": False}


@app.get("/auth/logout")
def logout():
    response = RedirectResponse(url="/")
    response.delete_cookie("aizen_user")
    return response

app.mount("/", StaticFiles(directory="static",html=True), name="static")