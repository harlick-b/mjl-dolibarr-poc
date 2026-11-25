PERMISSIONS_POLICY = (
    "accelerometer=(), autoplay=(), camera=(), display-capture=(), "
    "encrypted-media=(), fullscreen=(), geolocation=(), gyroscope=(), "
    "magnetometer=(), microphone=(), payment=(), "
    "publickey-credentials-get=(), usb=()"
)

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; base-uri 'self'; object-src 'none'; "
    "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self'; connect-src 'self'; frame-src blob:; "
    "worker-src 'self'; manifest-src 'self'"
)


def security_headers(
    *, browser_document: bool = False, secure: bool = False
) -> dict[str, str]:
    headers = {
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
        "Permissions-Policy": PERMISSIONS_POLICY,
    }
    if browser_document:
        policy = CONTENT_SECURITY_POLICY
        if secure:
            policy += "; upgrade-insecure-requests"
        headers.update(
            {
                "Content-Security-Policy": policy,
                "X-Frame-Options": "DENY",
            }
        )
    if secure:
        headers["Strict-Transport-Security"] = "max-age=31536000"
    return headers
