from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from typing import List, Optional
import os
import scraper

app = FastAPI(
    title="Movie Scraper API",
    description="Backend API for searching movie links from multiple sites.",
    version="1.1.0"
)

# Mount frontend directory
if os.path.exists("frontend"):
    app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
    app.mount("/js", StaticFiles(directory="frontend/js"), name="js")
    app.mount("/pages", StaticFiles(directory="frontend/pages"), name="pages")

@app.get("/")
async def get_homepage():
    """Serve the HTML homepage."""
    index_path = os.path.join("frontend", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Movie Scraper API is running. Visit /docs for API documentation."}

@app.get("/search")
async def search(q: str = Query(..., description="The movie title to search for")):
    """Search for movies across all supported sites."""
    if not q.strip():
        raise HTTPException(status_code=400, detail="Search query cannot be empty")
    
    results = scraper.search_all_sites(q)
    return {"query": q, "count": len(results), "results": results}

@app.get("/search/site")
async def search_by_site(
    site: str = Query(..., description="The site to search"),
    q: str = Query(..., description="The movie title to search for")
):
    """Search for movies on a specific site."""
    if site not in scraper.SITES:
        raise HTTPException(status_code=400, detail="Invalid site")
    
    results = scraper.search_site(site, q)
    return {"site": site, "query": q, "count": len(results), "results": results}

@app.get("/health")
async def health_check():
    """Health check endpoint for Render."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    # Use environment variable for port to support Render deployment
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
