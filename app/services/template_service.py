from datetime import date
from typing import Optional

from jinja2 import Template as JinjaTemplate


def render_post_body(
    template_text: str,
    outlet_name: str,
    title: str,
    description: Optional[str] = "",
    price: Optional[float] = None,
    original_price: Optional[float] = None,
    discount_pct: Optional[int] = None,
    post_date: Optional[date] = None,
) -> str:
    if post_date is None:
        post_date = date.today()
    day_name = post_date.strftime("%A")
    date_str = post_date.strftime("%B %d, %Y")

    price_str = f"${price:.2f}" if price is not None else ""
    original_price_str = f"${original_price:.2f}" if original_price is not None else ""

    ctx = {
        "outlet_name": outlet_name,
        "title": title,
        "description": description or "",
        "price": price_str,
        "original_price": original_price_str,
        "discount_pct": discount_pct or 0,
        "day_name": day_name,
        "date": date_str,
    }

    jinja = JinjaTemplate(template_text)
    rendered = jinja.render(**ctx)
    return rendered[:1500]


DEFAULT_TEMPLATE_BODY = (
    "{{ title }}\n\n"
    "{% if description %}{{ description }}\n\n{% endif %}"
    "{% if price %}Price: {{ price }}{% endif %}"
    "{% if original_price and price %} (was {{ original_price }}){% endif %}"
    "{% if discount_pct %} — Save {{ discount_pct }}%{% endif %}\n\n"
    "Available today at {{ outlet_name }}!"
)

TEMPLATE_OPTIONS = {
    "default": DEFAULT_TEMPLATE_BODY,
    "offer_focused": (
        "🔥 {{ title }}\n\n"
        "{{ description }}\n\n"
        "{% if price %}Special Price: {{ price }}{% endif %}"
        "{% if original_price %} | Regularly {{ original_price }}{% endif %}\n"
        "{% if discount_pct %}You save {{ discount_pct }}%!{% endif %}\n\n"
        "Visit {{ outlet_name }} today!"
    ),
    "event_style": (
        "📅 {{ day_name }} Special — {{ title }}\n\n"
        "{{ description }}\n\n"
        "{% if price %}Just {{ price }}{% endif %}"
        "{% if original_price %} ({{ original_price }} value){% endif %}\n\n"
        "Starts at {{ outlet_name }}. Don't miss out!"
    ),
    "short_simple": (
        "{{ title }}\n"
        "{% if price %}{{ price }}{% endif %}"
        "{% if discount_pct %} — {{ discount_pct }}% OFF{% endif %}\n\n"
        "{{ outlet_name }}"
    ),
}
