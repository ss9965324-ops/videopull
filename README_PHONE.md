# VideoPull — Phone-first MVP

This project is a mobile-friendly website, not an Android APK. It is designed to be opened in Chrome on a phone after deployment.

## Deploy using only your phone
1. Download and extract this ZIP using your phone's file manager (or a ZIP app).
2. Open github.com in Chrome and create a new public repository named `videopull`.
3. Upload the project files and folders from this ZIP. Keep `app.py`, `requirements.txt`, and `render.yaml` in the repository root, and keep `index.html` inside `static/`.
4. Open render.com in Chrome, sign in, choose **New → Blueprint**, and connect the GitHub repository.
5. Confirm the service settings from `render.yaml` and deploy.
6. When deployment succeeds, open the Render URL on your phone. You can use Chrome's **Add to Home screen** option for an app-like shortcut.

## Important
The website only works after a backend host deploys it. The ZIP itself is not a live public URL. Free hosting may sleep and has resource/bandwidth limits. Website support varies; it does not bypass DRM, login walls, private access, or copyright restrictions. Only download videos you own or are authorized to download. Add rate limits, abuse controls, cleanup, and monitoring before public launch.
