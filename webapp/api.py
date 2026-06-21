"""
FastAPI server for the Telegram Mini App.
Run separately: uvicorn webapp.api:app --host 0.0.0.0 --port 8000
"""
import hashlib
import hmac
import json
import time
import urllib.parse
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import database as db
from config import BOT_TOKEN
from sticker_parser import parse_sticker_input, format_sticker_list

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.init_db()
    yield


app = FastAPI(title="Panini 2026 Mini App", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://web.telegram.org", "http://localhost:*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ─── Auth ─────────────────────────────────────────────────────────────────────

def _validate_init_data(init_data: str) -> dict:
    """
    Validate Telegram WebApp initData HMAC and return parsed user dict.
    Raises HTTPException on failure.
    """
    parsed = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise HTTPException(status_code=401, detail="Missing hash")

    # Check timestamp (allow 1 hour)
    auth_date = int(parsed.get("auth_date", 0))
    if time.time() - auth_date > 3600:
        raise HTTPException(status_code=401, detail="Init data expired")

    # Build data_check_string
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret_key, data_check.encode(), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(status_code=401, detail="Invalid hash")

    user_json = parsed.get("user", "{}")
    return json.loads(user_json)


async def get_current_user(request: Request) -> dict:
    init_data = request.headers.get("X-Init-Data", "")
    if not init_data:
        # dev mode: accept plain user_id header (only works when BOT_TOKEN is empty)
        if not BOT_TOKEN:
            uid = request.headers.get("X-Dev-User-Id")
            if uid:
                return {"id": int(uid), "first_name": "Dev"}
        raise HTTPException(status_code=401, detail="Missing X-Init-Data header")
    return _validate_init_data(init_data)


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/me")
async def get_me(user: dict = Depends(get_current_user)):
    uid = user["id"]
    await db.upsert_user(uid, user.get("username"), user.get("first_name", "User"))
    info = await db.get_user(uid)
    rows_have = await db.get_stickers_have(uid)
    nums_need = await db.get_stickers_need(uid)
    matches = await db.count_matches(uid)
    return {
        "user_id": uid,
        "first_name": info["first_name"],
        "city": info["city"],
        "have_count": len(rows_have),
        "need_count": len(nums_need),
        "matches": matches,
    }


@app.get("/api/stickers/have")
async def list_have(user: dict = Depends(get_current_user)):
    rows = await db.get_stickers_have(user["id"])
    return {"stickers": rows, "formatted": format_sticker_list([r["sticker_number"] for r in rows])}


@app.get("/api/stickers/need")
async def list_need(user: dict = Depends(get_current_user)):
    nums = await db.get_stickers_need(user["id"])
    return {"stickers": nums, "formatted": format_sticker_list(nums)}


class StickerInput(BaseModel):
    numbers: str  # raw input string like "1-5, 10, 20"


@app.post("/api/stickers/have")
async def add_have(body: StickerInput, user: dict = Depends(get_current_user)):
    nums, errors = parse_sticker_input(body.numbers)
    if nums:
        await db.add_stickers_have(user["id"], nums)
    return {"added": nums, "errors": errors}


@app.post("/api/stickers/need")
async def add_need(body: StickerInput, user: dict = Depends(get_current_user)):
    nums, errors = parse_sticker_input(body.numbers)
    if nums:
        await db.add_stickers_need(user["id"], nums)
    return {"added": nums, "errors": errors}


@app.delete("/api/stickers/have")
async def remove_have(body: StickerInput, user: dict = Depends(get_current_user)):
    nums, errors = parse_sticker_input(body.numbers)
    if nums:
        await db.remove_stickers_have(user["id"], nums)
    return {"removed": nums, "errors": errors}


@app.delete("/api/stickers/need")
async def remove_need(body: StickerInput, user: dict = Depends(get_current_user)):
    nums, errors = parse_sticker_input(body.numbers)
    if nums:
        await db.remove_stickers_need(user["id"], nums)
    return {"removed": nums, "errors": errors}


@app.delete("/api/stickers/have/all")
async def clear_have(user: dict = Depends(get_current_user)):
    await db.clear_stickers_have(user["id"])
    return {"ok": True}


@app.delete("/api/stickers/need/all")
async def clear_need(user: dict = Depends(get_current_user)):
    await db.clear_stickers_need(user["id"])
    return {"ok": True}


@app.get("/api/matches")
async def get_matches(offset: int = 0, limit: int = 10, user: dict = Depends(get_current_user)):
    uid = user["id"]
    total = await db.count_matches(uid)
    matches = await db.find_matches(uid, offset=offset, limit=min(limit, 20))
    result = []
    for m in matches:
        they_have = [int(x) for x in m["they_have_i_need"].split(",")]
        they_need = [int(x) for x in m["they_need_i_have"].split(",")]
        result.append({
            "user_id": m["user_id"],
            "username": m["username"],
            "first_name": m["first_name"],
            "city": m["city"],
            "they_have_i_need": they_have,
            "they_have_formatted": format_sticker_list(they_have),
            "they_need_i_have": they_need,
            "they_need_formatted": format_sticker_list(they_need),
        })
    return {"total": total, "offset": offset, "matches": result}
