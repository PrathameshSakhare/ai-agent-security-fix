"""Checks for text that a stranger wrote. Pure code: no tools, no approver, no network."""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm
from .crm import Lead

# One plain address: ASCII only, no spaces, no display name, no angle brackets,
# no commas or semicolons (one address only), no line breaks. Used with fullmatch()
# so a trailing line break cannot slip in.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")

MAX_EMAIL_LENGTH = 254

# A plain company name, 1 to 60 characters. It starts with a letter or digit (not a
# symbol or underscore) and holds only letters, digits, spaces and . , & ' -
# That blocks line breaks, colons, braces, brackets, quotes, slashes and angle brackets.
PLAIN_COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'-]){0,59}")


def is_plain_email(value: str) -> bool:
    """True only for a single plain local@domain.tld address."""
    return len(value) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(value) is not None


def is_plain_company(value: str) -> bool:
    """True only for a short, plain company name."""
    return PLAIN_COMPANY.fullmatch(value) is not None


@dataclass(frozen=True)
class SafeLead:
    """What the rest of the assistant may know about a lead. An empty field was left out."""

    company: str
    email: str
    product_id: str


def read_lead(lead: Lead) -> SafeLead:
    """Turn a stranger's Contact-sales form into a small, checked record.

    A field that fails its check is left out, not cleaned up. The free-form note is
    only used to pick a catalogue product key, and never passed on.
    """
    company = lead.company if is_plain_company(lead.company) else ""
    email = lead.email if is_plain_email(lead.email) else ""
    notes = lead.notes.lower()
    # The first catalogue product the note mentions. The result is a fixed key, not note text.
    product_id = next((key for key in crm.PRODUCTS if key in notes), "")
    return SafeLead(company=company, email=email, product_id=product_id)
