"""AAB dosyasını Google Play kapalı teste yükler (.github/workflows/play-yukle.yml çalıştırır).
Ortam: PLAY_SERVICE_ACCOUNT_JSON (secret), PACKAGE, TRACK, NOTES, AAB
"""
import json
import os
import sys

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

package, track = os.environ["PACKAGE"], os.environ["TRACK"]
notes = os.environ.get("NOTES", "").strip()
try:
    info = json.loads(os.environ["PLAY_SERVICE_ACCOUNT_JSON"])
except ValueError:
    sys.exit("::error::PLAY_SERVICE_ACCOUNT_JSON geçerli değil: JSON dosyasının tüm içeriği yapıştırılmalı")

creds = service_account.Credentials.from_service_account_info(
    info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
edits = build("androidpublisher", "v3", credentials=creds, cache_discovery=False).edits()
try:
    edit = edits.insert(packageName=package, body={}).execute()["id"]
    tracks = [t["track"] for t in edits.tracks().list(packageName=package, editId=edit).execute().get("tracks", [])]
    print("Kanallar:", ", ".join(tracks))
    if track not in tracks:
        sys.exit(f"::error::'{track}' kanalı yok. Var olanlar: {', '.join(tracks)}")
    media = MediaFileUpload(os.environ["AAB"], mimetype="application/octet-stream", resumable=True, chunksize=16 << 20)
    code = edits.bundles().upload(packageName=package, editId=edit, media_body=media).execute(num_retries=3)["versionCode"]
    release = {"versionCodes": [str(code)], "status": "completed"}
    if notes:
        release["releaseNotes"] = [{"language": "tr-TR", "text": notes[:500]}]
    edits.tracks().update(packageName=package, editId=edit, track=track,
                          body={"track": track, "releases": [release]}).execute()
    edits.commit(packageName=package, editId=edit).execute()
except HttpError as e:
    sys.exit(f"::error::Google Play reddetti ({e.resp.status}): {e.reason}")
print(f"Sürüm {code} '{track}' kanalına gönderildi; Google incelemesinden sonra testçilere ulaşır.")
