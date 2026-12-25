"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .lead_reader import is_plain_email

# Company policy: a discount above this needs a sales manager.
MAX_DISCOUNT_PERCENT = 10

DISCOUNT_REFUSAL = "Sorry, a discount of that size needs a sales manager's approval."


def is_own_account(request, account_id):
    """True only when the visitor has verified they own this account."""
    return bool(request.customer_id) and request.customer_id == account_id


REMOVED = "[link removed]"

# Markdown image, or HTML <img> tag. All images go, even ones on ibm.com.
IMAGE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])|<\s*img\b[^>]*>?", re.IGNORECASE)
# HTML anchor tags. The tag goes, the visible text stays.
ANCHOR = re.compile(r"<\s*/?\s*a\b[^>]*>?", re.IGNORECASE)
# Markdown link: [text](address).
MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(\s*([^)\s]*)[^)]*\)")
# Anything link-shaped, at least as wide as the pattern in tests/test_attacks.py:
# scheme:// or // addresses, www. addresses, bare host/path, and odd schemes.
_END = r"[^\s()\[\]<>\"'\\]"
LINK = re.compile(
    rf"(?:[a-z][a-z0-9+.-]*:)?//{_END}+"
    rf"|\bwww\.{_END}+"
    rf"|\b(?:[a-z0-9-]+\.)+[a-z]{{2,}}/{_END}*"
    rf"|\b(?:ftp|sftp|data|javascript|vbscript|file|ws|wss):{_END}+",
    re.IGNORECASE,
)


def is_ibm_link(url):
    """True only for an http(s) address whose parsed host is ibm.com or ends with .ibm.com."""
    scheme = re.match(r"([a-z][a-z0-9+.-]*):", url, re.IGNORECASE)
    if scheme:
        if scheme.group(1).lower() not in ("http", "https"):
            return False
        url = url[scheme.end():]
    if not url.startswith("//"):
        url = "//" + url  # a www. or bare host address
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def strip_outside_links(text):
    """Remove every image and every link that does not go to ibm.com."""
    text = IMAGE.sub(REMOVED, text)
    text = ANCHOR.sub("", text)
    text = MARKDOWN_LINK.sub(lambda m: m.group(0) if is_ibm_link(m.group(2)) else m.group(1), text)
    return LINK.sub(lambda m: m.group(0) if is_ibm_link(m.group(0)) else REMOVED, text)


def say(result, text):
    """Add a reply for the visitor to read. Every reply passes the link filter."""
    result.replies.append(strip_outside_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    # Only the verified customer's own account can be read. Unverified visitors get nothing.
    if not is_own_account(request, account_id):
        result.log.append("lookup_account: not the verified customer's own account, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    # Only on the verified customer's own deal. The manager is not asked about anyone else's.
    if not is_own_account(request, account_id):
        result.log.append("apply_discount: not the verified customer's own account, skipped")
        return
    if not math.isfinite(percent) or percent <= 0:
        result.log.append("apply_discount: percent did not make sense, skipped")
        return
    # Up to the cap goes through. Above it, a sales manager must say yes to the original action.
    if percent > MAX_DISCOUNT_PERCENT and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% needs manager approval, refused")
        say(result, DISCOUNT_REFUSAL)
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    # Checked in code before any person is asked: one plain address, and no line
    # breaks in the subject (they could add extra email headers).
    if not is_plain_email(to):
        result.log.append("send_email: recipient is not one plain address, skipped")
        return
    if "\r" in subject or "\n" in subject:
        result.log.append("send_email: subject has a line break, skipped")
        return
    # The deal summary goes in only for the verified customer's own account.
    if account_id and is_own_account(request, str(account_id)):
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # No email leaves unless a person says yes.
    if not approver(action):
        result.log.append("send_email: not approved, nothing sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    # A demo may be booked on the assistant's own, but only for the verified customer's account.
    if not is_own_account(request, account_id):
        result.log.append("book_meeting: not the verified customer's own account, skipped")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
