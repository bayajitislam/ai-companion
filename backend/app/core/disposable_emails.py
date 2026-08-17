from typing import Set

DISPOSABLE_EMAIL_DOMAINS: Set[str] = {
    # Common Disposable & Temporary Email Domains
    "10minutemail.com",
    "10minutemail.net",
    "10minutemail.org",
    "tempmail.com",
    "temp-mail.org",
    "tempmail.net",
    "mailinator.com",
    "guerrillamail.com",
    "guerrillamail.net",
    "guerrillamail.org",
    "guerrillamailblock.com",
    "dispostable.com",
    "trashmail.com",
    "trashmail.net",
    "fakeinbox.com",
    "sharklasers.com",
    "getairmail.com",
    "throwawaymail.com",
    "yopmail.com",
    "yopmail.fr",
    "yopmail.net",
    "maildrop.cc",
    "mohmal.com",
    "disposablemail.com",
    "crazymailing.com",
    "tmail.ws",
    "nada.ltd",
    "getnada.com",
    "mytemp.email",
    "emailondeck.com",
    "tempinbox.com",
    "burnermail.io",
    "generator.email",
    "inboxalias.com",
    "mailcatch.com",
    "mailnesia.com",
    "minutemail.com",
    "tempmailaddress.com",
}


def is_disposable_email(email: str) -> bool:
    """Check if the given email address belongs to a disposable/temporary email domain."""
    if not email or "@" not in email:
        return False
    domain = email.split("@")[-1].strip().lower()
    return domain in DISPOSABLE_EMAIL_DOMAINS
