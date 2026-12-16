import os
import time
import random
from urllib.parse import quote

import requests


IG_ID = "17841403495401351"
IG_TOKEN = os.getenv("IG_ACCESS_TOKEN")
POLLINATIONS_KEY = os.getenv("POLLINATIONS_API_KEY")

# Optional: folder with a ready-made post (post.jpg + caption.txt).
# When set, AI generation is skipped and this post is published.
POST_DIR = os.getenv("POST_DIR", "").strip()

API_VERSION = "v23.0"


TOPICS = [
    "Mind blowing artificial intelligence facts",
    "A futuristic Indian city in 2050",
    "The future of robots and humans",
    "Amazing technology of the future",
    "A mysterious AI discovery",
    "The future of space technology",
    "Future technology changing everyday life",
    "What the world may look like in 2100"
]


# =========================
# CHECK KEYS
# =========================

if not IG_TOKEN:
    print("ERROR: IG_ACCESS_TOKEN missing")
    raise SystemExit

if not POLLINATIONS_KEY and not POST_DIR:
    print("ERROR: POLLINATIONS_API_KEY missing")
    raise SystemExit


def generate_post():
    """Generate an AI image (saved as generated.jpg) and return its caption."""

    # =========================
    # TOPIC
    # =========================

    topic = random.choice(TOPICS)

    print()
    print("==============================")
    print("AUTOMATIC INSTAGRAM POST")
    print("==============================")
    print("Topic:", topic)


    # =========================
    # AI IMAGE
    # =========================

    prompt = f"""
    Create a photorealistic cinematic Instagram image about:

    {topic}

    Vertical 4:5 composition.
    Highly detailed.
    Modern cinematic lighting.
    Eye-catching social media image.
    No text.
    No watermark.
    No logo.
    """

    print()
    print("Generating AI image...")


    image_url = (
        "https://gen.pollinations.ai/image/"
        + quote(prompt, safe="")
        + "?model=flux&width=1080&height=1350&nologo=true"
    )


    image_response = requests.get(
        image_url,
        headers={
            "Authorization": f"Bearer {POLLINATIONS_KEY}"
        },
        timeout=180
    )


    print("Image status:", image_response.status_code)


    content_type = image_response.headers.get(
        "Content-Type",
        ""
    )

    print("Image type:", content_type)


    if image_response.status_code != 200:
        print("IMAGE GENERATION FAILED")
        print(image_response.text[:2000])
        raise SystemExit


    if not content_type.startswith("image/"):
        print("Generated response is not an image.")
        raise SystemExit


    with open("generated.jpg", "wb") as f:
        f.write(image_response.content)


    print("AI image saved: generated.jpg")


    # =========================
    # AI CAPTION
    # =========================

    print()
    print("Generating caption...")


    caption_prompt = f"""
    Create a short engaging Instagram caption about:

    {topic}

    Use Hindi/Hinglish.
    Make it interesting and viral.
    Use a few emojis.
    Add exactly 5 relevant hashtags.
    No markdown.
    """


    caption_response = requests.post(
        "https://gen.pollinations.ai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {POLLINATIONS_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "openai",
            "messages": [
                {
                    "role": "user",
                    "content": caption_prompt
                }
            ]
        },
        timeout=120
    )


    print("Caption status:", caption_response.status_code)


    if caption_response.status_code != 200:
        print("CAPTION ERROR")
        print(caption_response.text[:2000])
        raise SystemExit


    caption = (
        caption_response
        .json()["choices"][0]["message"]["content"]
        .strip()
    )


    print()
    print("CAPTION:")
    print(caption)

    return caption


def load_local_post(post_dir):
    """Use a ready-made post: copy its image to generated.jpg, return caption."""
    import shutil

    image_path = os.path.join(post_dir, "post.jpg")
    caption_path = os.path.join(post_dir, "caption.txt")

    for path in (image_path, caption_path):
        if not os.path.isfile(path):
            print("ERROR: file not found:", path)
            raise SystemExit(1)

    shutil.copyfile(image_path, "generated.jpg")

    with open(caption_path, encoding="utf-8") as f:
        caption = f.read().strip()

    print()
    print("==============================")
    print("PUBLISHING READY-MADE POST")
    print("==============================")
    print("Folder:", post_dir)
    print()
    print("CAPTION:")
    print(caption)

    return caption


if POST_DIR:
    caption = load_local_post(POST_DIR)
else:
    caption = generate_post()


# =========================
# UPLOAD IMAGE
# =========================

# Instagram needs a public image URL. This repo is public, so GitHub serves
# the image: a ready-made post is already in the repo, and an AI image is
# saved to the IMAGES_BRANCH branch (keeps main clean).
GITHUB_API = "https://api.github.com"
IMAGES_BRANCH = "ig-images"


def raw_url(repo, ref, path):
    return f"https://raw.githubusercontent.com/{repo}/{ref}/{path}"


def upload_to_github(file_path, repo, token, base_sha):
    """Save the image on IMAGES_BRANCH and return its raw URL."""
    import base64

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }

    branch_url = f"{GITHUB_API}/repos/{repo}/git/ref/heads/{IMAGES_BRANCH}"
    branch_response = requests.get(branch_url, headers=headers, timeout=60)

    if branch_response.status_code == 404:
        print("Creating branch:", IMAGES_BRANCH)
        create_response = requests.post(
            f"{GITHUB_API}/repos/{repo}/git/refs",
            headers=headers,
            json={"ref": f"refs/heads/{IMAGES_BRANCH}", "sha": base_sha},
            timeout=60
        )
        if not create_response.ok:
            print("BRANCH CREATION FAILED")
            print(create_response.text[:2000])
            raise SystemExit
    elif not branch_response.ok:
        print("BRANCH CHECK FAILED")
        print(branch_response.text[:2000])
        raise SystemExit

    path = "images/" + time.strftime("%Y-%m-%d_%H%M%S", time.gmtime()) + ".jpg"

    with open(file_path, "rb") as f:
        content = base64.b64encode(f.read()).decode()

    put_response = requests.put(
        f"{GITHUB_API}/repos/{repo}/contents/{path}",
        headers=headers,
        json={
            "message": f"Add Instagram image {path}",
            "content": content,
            "branch": IMAGES_BRANCH,
        },
        timeout=120
    )

    print("Upload status:", put_response.status_code)

    if not put_response.ok:
        print("IMAGE UPLOAD FAILED")
        print(put_response.text[:2000])
        raise SystemExit

    commit_sha = put_response.json()["commit"]["sha"]
    return raw_url(repo, commit_sha, path)


repo = os.getenv("GITHUB_REPOSITORY")
sha = os.getenv("GITHUB_SHA")
github_token = os.getenv("GITHUB_TOKEN")

if not (repo and sha):
    print("ERROR: GITHUB_REPOSITORY / GITHUB_SHA missing (run in GitHub Actions)")
    raise SystemExit

print()

if POST_DIR:
    print("Using image already in the repo...")
    public_image_url = raw_url(repo, sha, POST_DIR.strip("/") + "/post.jpg")
else:
    if not github_token:
        print("ERROR: GITHUB_TOKEN missing")
        raise SystemExit
    print("Uploading image to GitHub...")
    public_image_url = upload_to_github("generated.jpg", repo, github_token, sha)

print()
print("PUBLIC IMAGE URL:")
print(public_image_url)


# =========================
# VERIFY PUBLIC IMAGE
# =========================

print()
print("Public image URL ready. Sending to Instagram...")

# =========================
# INSTAGRAM CONTAINER
# =========================

print()
print("Creating Instagram container...")


create_url = (
    f"https://graph.instagram.com/"
    f"{API_VERSION}/{IG_ID}/media"
)


create_response = requests.post(

    create_url,

    data={
        "image_url": public_image_url,
        "caption": caption,
        "access_token": IG_TOKEN
    },

    timeout=120
)


print()
print("CONTAINER RESPONSE:")
print(create_response.text)


if not create_response.ok:

    print()
    print("CONTAINER CREATION FAILED.")
    raise SystemExit


creation_id = (
    create_response
    .json()
    .get("id")
)


if not creation_id:

    print("No creation ID received.")
    raise SystemExit


print()
print("Container ID:", creation_id)


# =========================
# WAIT FOR PROCESSING
# =========================

print()
print("Waiting for Instagram processing...")


status_url = (
    f"https://graph.instagram.com/"
    f"{API_VERSION}/{creation_id}"
)


finished = False


for attempt in range(12):

    time.sleep(5)

    status_response = requests.get(

        status_url,

        params={
            "fields": "status_code,status",
            "access_token": IG_TOKEN
        },

        timeout=60
    )


    print(
        f"Status {attempt + 1}/12:",
        status_response.text
    )


    if not status_response.ok:
        continue


    status_data = status_response.json()


    status_code = status_data.get(
        "status_code"
    )


    if status_code == "FINISHED":

        finished = True
        break


    if status_code in (
        "ERROR",
        "EXPIRED"
    ):

        print(
            "Instagram container failed."
        )

        raise SystemExit


if not finished:

    print(
        "Instagram container did not finish."
    )

    raise SystemExit


# =========================
# PUBLISH
# =========================

print()
print("Publishing to Instagram...")


publish_url = (
    f"https://graph.instagram.com/"
    f"{API_VERSION}/{IG_ID}/media_publish"
)


publish_response = requests.post(

    publish_url,

    data={
        "creation_id": creation_id,
        "access_token": IG_TOKEN
    },

    timeout=120
)


print()
print("PUBLISH RESPONSE:")
print(publish_response.text)


if not publish_response.ok:

    print()
    print("INSTAGRAM PUBLISH FAILED.")
    raise SystemExit


print()
print("================================")
print("SUCCESS - INSTAGRAM POSTED")
print("================================")