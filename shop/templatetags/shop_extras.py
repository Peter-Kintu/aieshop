from django import template

register = template.Library()

@register.filter
def sum_products_base_price(products):
    """
    Calculates the sum of the 'base_price' attribute for all Product objects in a queryset or list.
    """
    return sum(float(p.base_price) for p in products if hasattr(p, 'base_price'))