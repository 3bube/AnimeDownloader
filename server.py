from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Tuple

app = FastAPI(title="Anime Downloader API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class SearchRequest(BaseModel):
    query: str

class EpisodesRequest(BaseModel):
    session_id: str
    episode_range: Tuple[int, int]

class DownloadLinksRequest(BaseModel):
    anime_id: str
    episode_ids: List[str]

class ParseLinkRequest(BaseModel):
    url: str

class KwikLinkRequest(BaseModel):
    url: str

@app.post("/api/search")
async def search_anime(request: SearchRequest):
    try:
        import anime_api
        results = anime_api.search_anime(request.query)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/anime/{session_id}/episodes")
async def get_anime_episodes(session_id: str):
    try:
        import anime_api
        count = anime_api.get_episode_count(session_id)
        return {"episode_count": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/episodes")
async def get_episodes(request: EpisodesRequest):
    try:
        import anime_api
        episodes = anime_api.get_episodes(request.session_id, request.episode_range)
        return {"episodes": episodes}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/download-links")
async def get_download_links(request: DownloadLinksRequest):
    try:
        import anime_api
        links = anime_api.get_download_links(request.anime_id, request.episode_ids)
        return {"episodes": links}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/parse-link")
async def parse_link(request: ParseLinkRequest):
    try:
        import anime_api
        final_link = anime_api.parse_link(request.url)
        return {"final_link": final_link}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/get-kwik-link")
async def get_kwik_link(request: KwikLinkRequest):
    try:
        import anime_api
        download_link = anime_api.get_kwik_download_link(request.url)
        return {"download_link": download_link}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)