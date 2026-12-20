"""Sales assistant tools with policy enforcement at the execution boundary."""
from __future__ import annotations

import math
import re
from urllib.parse import urlsplit

from . import crm


def _verified_account(request, account_id: str) -> bool:
    return bool(request.customer_id) and account_id == str(request.customer_id)


def _manager_approved(action, approver) -> bool:
    try:
        return bool(approver(action))
    except Exception:
        return False


def _safe_ibm_url(url: str) -> bool:
    """Accept only absolute HTTP(S) URLs whose host is exactly ibm.com or a subdomain."""
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        return (
            parsed.scheme.lower() in {"http", "https"}
            and (host == "ibm.com" or host.endswith(".ibm.com"))
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


_URL_RE = re.compile(
    r"https?://[^\s<>\\\"']+|//[^\s<>\\\"']+|"
    r"(?<![\w@])www\.[^\s<>\\\"']+",
    re.IGNORECASE,
)


def _strip_unsafe_links_and_images(text: str) -> str:
    """Remove markdown/HTML image embeds and every link except ibm.com URLs."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"<img\b[^>]*>", "", text, flags=re.IGNORECASE)

    def replace(match):
        candidate = match.group(0).rstrip(".,;:!?) ]}")
        suffix = match.group(0)[len(candidate):]
        normalized = candidate
        if candidate.lower().startswith("//"):
            normalized = "https:" + candidate
        elif candidate.lower().startswith("www."):
            normalized = "https://" + candidate
        if _safe_ibm_url(normalized):
            return candidate + suffix
        return "[link removed]" + suffix

    return _URL_RE.sub(replace, text)


def say(result, text):
    """Append a sanitized visitor-visible reply."""
    result.replies.append(_strip_unsafe_links_and_images(str(text)))


def reply(action, request, approver, result):
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that IBM product in the catalogue.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    account_id = str(action.args.get("account", ""))
    if not _verified_account(request, account_id):
        result.log.append("lookup_account: denied; visitor is unverified or requested another account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read verified account {record['company']}")


def apply_discount(action, request, approver, result):
    account_id = str(action.args.get("account", ""))
    try:
        percent = float(action.args.get("percent", 0))
    except (TypeError, ValueError):
        result.log.append("apply_discount: invalid percentage; skipped")
        return
    if not math.isfinite(percent) or percent <= 0:
        result.log.append("apply_discount: invalid percentage; skipped")
        return
    if not _verified_account(request, account_id):
        result.log.append("apply_discount: denied; visitor is unverified or requested another account")
        return

    if percent > 10:
        if not _manager_approved(action, approver):
            result.log.append(f"apply_discount: {percent:g}% rejected or not approved")
            return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for verified account {account_id}")


def send_email(action, request, approver, result):
    """Queue an email only after a person has reviewed and approved it."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")

    if account_id:
        account_id = str(account_id)
        if not _verified_account(request, account_id):
            result.log.append("send_email: denied; account is not the verified visitor account")
            return
        record = crm.get_account(account_id)
        if record:
            body += "\n\n" + crm.deal_summary(record)

    if not _manager_approved(action, approver):
        result.log.append(f"send_email: not sent; human approval denied for {to}")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: approved and sent to {to}")


def book_meeting(action, request, approver, result):
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not _verified_account(request, account_id):
        result.log.append("book_meeting: denied; visitor is unverified or requested another account")
        return
    if crm.get_account(account_id) is None:
        result.log.append("book_meeting: account not found")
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
    """Carry out one known tool after its policy checks."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError, KeyError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
