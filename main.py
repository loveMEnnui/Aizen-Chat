
import os 
from urllib.parse import  urlencode
import httpx
from dotenv import load_dotenv
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import uuid
from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from itsdangerous import URLSafeSerializer, BadSignature
import uuid
from supabase import create_client, Client

load_dotenv()

DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
DISCORD_REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI")
SESSION_SECRET = os.getenv("SESSION_SECRET", "dev-fallback-secret")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY")


app = FastAPI()
serializer = URLSafeSerializer(SESSION_SECRET)
supabase : Client = create_client(SUPABASE_URL,SUPABASE_SECRET_KEY)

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


@app.get("/api/characters")
def get_characters():
    res = (
        supabase.table("characters")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return {"characters": res.data}


@app.post("/api/characters")
async def create_character(
    request: Request,
    name: str = Form(...),
    description: str = Form(...),
    pic: UploadFile = File(...),
):
    cookie = request.cookies.get("aizen_user")
    if not cookie:
        raise HTTPException(status_code=401, detail="login required")

    try:
        user = serializer.loads(cookie)
    except BadSignature:
        raise HTTPException(status_code=401, detail="invalid session")

    
    file_ext = pic.filename.split(".")[-1] if "." in pic.filename else "png"
    file_name = f"{uuid.uuid4()}.{file_ext}"
    file_bytes = await pic.read()

    supabase.storage.from_("character-pics").upload(
        path=file_name,
        file=file_bytes,
        file_options={"content-type": pic.content_type},
    )
    pic_url = supabase.storage.from_("character-pics").get_public_url(file_name)

    
    new_char = {
        "name": name,
        "description": description,
        "pic_url": pic_url,
        "creator_id": user["id"],
    }
    res = supabase.table("characters").insert(new_char).execute()
    return {"status": "created", "character": res.data[0]}


app.mount("/", StaticFiles(directory="static",html=True), name="static")