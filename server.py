from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Tuple
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Create a persistent thread pool executor to maintain Playwright context
executor = ThreadPoolExecutor(max_workers=1)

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
        loop = asyncio.get_event_loop()
        import anime_api
        results = await loop.run_in_executor(executor, anime_api.search_anime, request.query)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/anime/{session_id}/episodes")
async def get_anime_episodes(session_id: str):
    try:
        loop = asyncio.get_event_loop()
        import anime_api
        count = await loop.run_in_executor(executor, anime_api.get_episode_count, session_id)
        return {"episode_count": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/episodes")
async def get_episodes(request: EpisodesRequest):
    try:
        loop = asyncio.get_event_loop()
        import anime_api
        episodes = await loop.run_in_executor(executor, anime_api.get_episodes, request.session_id, request.episode_range)
        return {"episodes": episodes}
    except Exception as e:
        print(f"Error in get_episodes: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/download-links")
async def get_download_links(request: DownloadLinksRequest):
    try:
        loop = asyncio.get_event_loop()
        import anime_api
        links = await loop.run_in_executor(executor, anime_api.get_download_links, request.anime_id, request.episode_ids)
        return {"episodes": links}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/parse-link")
async def parse_link(request: ParseLinkRequest):
    try:
        loop = asyncio.get_event_loop()
        import anime_api
        final_link = await loop.run_in_executor(executor, anime_api.parse_link, request.url)
        return {"final_link": final_link}
    except Exception as e:
        error_msg = f"Failed to parse download link: {str(e)}"
        raise HTTPException(status_code=500, detail=error_msg)

@app.post("/api/get-kwik-link")
async def get_kwik_link(request: KwikLinkRequest):
    try:
        loop = asyncio.get_event_loop()
        import anime_api
        download_link = await loop.run_in_executor(executor, anime_api.get_kwik_download_link, request.url)
        return {"download_link": download_link}
    except Exception as e:
        error_msg = f"Failed to get download link: {str(e)}"
        raise HTTPException(status_code=500, detail=error_msg)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)