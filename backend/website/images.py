import re

# Cloudinary can hand out a smaller, lighter copy of any picture: add a size to the address.
_CLOUDINARY = re.compile(r"^(https?://res\.cloudinary\.com/[^/]+/image/upload/)(?!f_auto|q_auto|w_|c_)(.+)$")


def resized(url, width):
    """The same picture at most `width` px wide, in the best format for the visitor's browser.
    Pictures that are not on Cloudinary (local files) are returned unchanged."""
    match = _CLOUDINARY.match(url or "")
    return f"{match[1]}f_auto,q_auto,w_{width},c_limit/{match[2]}" if match else url
