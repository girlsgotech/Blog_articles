import os
import glob
import base64
import requests
import frontmatter
import markdown

WP_URL = os.environ["WP_URL"].rstrip("/")
WP_USER = os.environ["WP_USER"]
WP_PASSWORD = os.environ["WP_APP_PASSWORD"]

credentials = f"{WP_USER}:{WP_PASSWORD}"
token = base64.b64encode(credentials.encode()).decode("utf-8")
headers = {
    "Authorization": f"Basic {token}",
    "Content-Type": "application/json"
}

def get_or_create_terms(endpoint, names):
    """Fetches existing WordPress category/tag IDs by name, or creates them if missing."""
    if not names:
        return []
    if isinstance(names, str):
        names = [n.strip() for n in names.split(",") if n.strip()]
    
    term_ids = []
    for name in names:
        res = requests.get(
            f"{WP_URL}/wp-json/wp/v2/{endpoint}",
            params={"search": name},
            headers=headers
        ).json()
        
        if isinstance(res, list):
            matched = [t["id"] for t in res if t.get("name", "").lower() == name.lower()]
            if matched:
                term_ids.append(matched[0])
                continue
        
        created = requests.post(
            f"{WP_URL}/wp-json/wp/v2/{endpoint}",
            json={"name": name},
            headers=headers
        ).json()
        if isinstance(created, dict) and "id" in created:
            term_ids.append(created["id"])
            
    return term_ids

for filepath in glob.glob("posts/*.md"):
    post = frontmatter.load(filepath)
    title = post.get("title", "Untitled Post")
    status = post.get("status", "draft")
    description = post.get("excerpt") or post.get("description", "")
    
    categories = get_or_create_terms("categories", post.get("categories", []))
    tags = get_or_create_terms("tags", post.get("tags", []))
    
    html_content = markdown.markdown(post.content, extensions=["tables", "fenced_code"])
    slug = os.path.splitext(os.path.basename(filepath))[0]

    search_res = requests.get(
        f"{WP_URL}/wp-json/wp/v2/posts",
        params={"slug": slug, "status": "any"},
        headers=headers
    ).json()

    payload = {
        "title": title,
        "content": html_content,
        "excerpt": description,
        "status": status,
        "slug": slug,
        "categories": categories,
        "tags": tags,
        "meta": {
            # Yoast SEO
            "_yoast_wpseo_metadesc": description,
            "_yoast_wpseo_opengraph-description": description,
            "_yoast_wpseo_twitter-description": description,
            # Rank Math SEO
            "rank_math_description": description,
            "rank_math_facebook_description": description,
            "rank_math_twitter_description": description,
            # All in One SEO (AIOSEO)
            "_aioseo_description": description,
            "_aioseo_og_description": description,
            "_aioseo_twitter_description": description
        }
    }

    if isinstance(search_res, list) and search_res:
        post_id = search_res[0]["id"]
        res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", json=payload, headers=headers)
        print(f"Updated '{title}': {res.status_code}")
    else:
        res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts", json=payload, headers=headers)
        print(f"Created '{title}': {res.status_code}")
