# Deployment Guide for Render

This project is optimized for deployment on [Render](https://render.com).

## Steps to Deploy

1.  **Create a GitHub Repository**: Upload all the files in this project to a new repository.
2.  **Connect to Render**:
    *   Log in to Render and click **New +** > **Web Service**.
    *   Connect your GitHub repository.
3.  **Configure Service**:
    *   **Name**: `movie-scraper-api`
    *   **Environment**: `Python 3`
    *   **Build Command**: `pip install -r requirements.txt`
    *   **Start Command**: `uvicorn api:app --host 0.0.0.0 --port $PORT`
4.  **Advanced Settings**:
    *   Render will automatically detect the `render.yaml` file if you use the "Blueprint" feature, which handles all configurations for you.

## Features
*   **Auto-Port Detection**: The API uses the `$PORT` environment variable required by Render.
*   **Health Check**: Includes a `/health` endpoint for monitoring.
*   **Static Homepage**: Serves a modern UI at the root URL (`/`).
