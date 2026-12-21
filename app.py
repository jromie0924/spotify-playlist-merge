import os
import requests
import spotipy
import time
from spotipy.oauth2 import SpotifyOAuth

from dotenv import load_dotenv


ME = "Jackson Romie"

class PlaylistLogic:
  def __init__(self):
    self.auth_token = self.authorize()
    
  def authorize(self):
    sp = spotipy.Spotify(
      auth_manager=SpotifyOAuth(
          client_id=os.getenv("CLIENT_ID"),
          client_secret=os.getenv("CLIENT_SECRET"),
          redirect_uri="http://127.0.0.1:8888/callback",
          scope="playlist-read-private playlist-read playlist-modify-private playlist-modify playlist-modify-public",
      )
    )
    access_token = sp.auth_manager.get_access_token(as_dict=False)
    self._auth_handle = sp
    return access_token
    
  @staticmethod
  def get_duplicate_ids(items: list[dict]):
    count_tracker = {}
    for item in items:
      name = item.get('name')
      if name not in count_tracker:
        count_tracker[name] = {"count": 1, "ids": [{"id": item.get("id"), "owner": item.get("owner").get("display_name")}]}
      else:
        count_tracker[name]["count"] += 1
        count_tracker[name]["ids"].append({"id": item.get("id"), "owner": item.get("owner").get("display_name")})
    
    duplicates = [{"name": name,"ids": value.get('ids')} for name, value in count_tracker.items() if value.get('count') > 1]
    return duplicates
    

  def remove_duplicate_playlists(self):
    playlists: list[str] = []
    limit = 50
    offset = 0
    uri = "https://api.spotify.com/v1/me/playlists"
    headers = {
      "Authorization": f"Bearer {self.auth_token}"
    }
    playlists = []
    while True:
      params = {
        "limit": limit,
        "offset": offset
      }
      response = requests.get(url=uri, params=params, headers=headers)
      data = response.json()
      playlists.extend(data.get('items'))
      if data.get('next') is None:
        break
      offset += limit
      time.sleep(0.1) # rate limit
    duplicates = PlaylistLogic.get_duplicate_ids(playlists)
    self.merge_and_eliminate_duplicates(duplicates=duplicates)
  
  def merge_and_eliminate_duplicates(self, duplicates: list[dict]):
    for duplicate in duplicates:
      owners = set([item.get('owner') for item in duplicate.get('ids')])
      
      if len(owners) > 1: # originally a bookmarked playlist I did not create
        # unfollow the one I own
        id = [id.get('id') for id in duplicate.get('ids') if id.get('owner') == ME][0]
        self._auth_handle.current_user_unfollow_playlist(playlist_id=id)
      else:
        playlists = []
        headers = {
          "Authorization": f"Bearer {self.auth_token}"
        }
        uri = "https://api.spotify.com/v1/playlists"
        for item in duplicate.get('ids'):
          id = item.get('id')
          response = requests.get(url=f"{uri}/{id}", headers=headers)
          time.sleep(0.1) # rate limit
          data = response.json()
          playlists.append(data)
        playlists.sort(key=lambda pl: pl.get('items').get('total'))
        id_to_remove = playlists.pop(0).get('id')
        self._auth_handle.current_user_unfollow_playlist(playlist_id=id_to_remove)
          
    


if __name__ == "__main__":
  load_dotenv()
  pl = PlaylistLogic()
  pl.remove_duplicate_playlists()
  
  print("Duplicates removed.")
  