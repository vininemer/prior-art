import json
import urllib.request

from retry import retry


def fetch_items(url):
    def get():
        with urllib.request.urlopen(url, timeout=10) as resp:
            return json.load(resp)

    data = retry(get)
    return data["items"]
