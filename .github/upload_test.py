import os, sys, time, requests
src = open("post.py").read()
a = src.index("GITHUB_API ="); b = src.index("repo = os.getenv")
exec(src[a:b])
url = upload_to_github("posts/robot-fact/post.jpg", os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"], sys.argv[1])
print(url)
r = requests.head(url, timeout=30); print(r.status_code, r.headers.get("content-type"))
