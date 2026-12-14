import os
import glob
import base64
import requests
import frontmatter
import markdown

WP_URL = os.environ["WP_URL"]
WP_USER = os.environ["WP_USER"]
WP_PASSWORD = os.environ["WP_APP_PASSWORD"]

# Encode credentials for Basic Auth
credentials = f"{WP_USER}:{WP_PASSWORD}"
token = base64.b64encode(credentials.encode()).decode("utf-8")
headers = {
    "Authorization": f"Basic {token}",
    "Content-Type": "application/json"
}

# Look for all .md files inside the 'posts' folder
for filepath in glob.glob("posts/*.md"):
    post = frontmatter.load(filepath)
    title = post.get("title", "Untitled Post")
    status = post.get("status", "draft") # Defaults to 'draft' unless set to 'publish'
    html_content = markdown.markdown(post.content)
    slug = os.path.splitext(os.path.basename(filepath))[0]

    # Check if a post with this slug already exists
    search_res = requests.get(f"{WP_URL}/wp-json/wp/v2/posts?slug={slug}&status=any", headers=headers).json()

    payload = {
        "title": title,
        "content": html_content,
        "status": status,
        "slug": slug
    }

    if search_res:
        # Update existing post
        post_id = search_res[0]["id"]
        res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", json=payload, headers=headers)
        print(f"Updated '{title}': {res.status_code}")
    else:
        # Create new post
        res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts", json=payload, headers=headers)
        print(f"Created '{title}': {res.status_code}")
