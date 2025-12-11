import re

def slugify_org_name(name: str) -> str:
    # Lowercase, remove non-alphanumerics, replace spaces/underscores with hyphens
    slug = name.lower()
    slug = re.sub(r"[^a-z0-9\s_-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    return slug

def org_collection_name(name: str) -> str:
    return f"org_{slugify_org_name(name)}"
